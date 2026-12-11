"""整页连续朗读合成：消除分段合成的段落静音与语音起势重置。

- 每页三段合并为一段连续文本，一次性 edge-tts 合成（语流连贯）
- 段落高亮时间点按各段字符占比在整页时长内线性分配
- 仅第 1 页念主标题，与正文之间保留 0.5s 自然停顿
"""
import asyncio
import json
import re
import shutil
import ssl
import subprocess
from pathlib import Path

import edge_tts

ROOT = Path(__file__).parent
SCRIPT = ROOT / "narration_script.json"
OUT = ROOT / "assets" / "audio"
VOICE = "zh-CN-YunjianNeural"
RATE = "-15%"  # 儿童绘本年长节奏，放慢约 15%
TITLE_GAP = 0.55   # 标题与正文之间的自然停顿（秒）
LEAD = 0.28        # 页首引导静音（秒）


def clean(text: str) -> str:
    text = re.sub(r"（[^）]*）", "", text)   # 去注音
    text = text.replace('"', "").replace('"', "")  # 去引号，避免读出来生硬
    return text.strip()


def make_ssl() -> ssl.SSLContext:
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


async def synth(text: str, out_mp3: Path) -> None:
    for attempt in range(4):
        try:
            comm = edge_tts.Communicate(text=text, voice=VOICE, rate=RATE)
            await comm.save(str(out_mp3))
            if out_mp3.stat().st_size > 800:
                return
            raise RuntimeError("tiny audio")
        except Exception:
            if attempt == 3:
                raise
            await asyncio.sleep(1.5 * (attempt + 1))


def duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())


def add_silence(sec: float, out_wav: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
         f"anullsrc=r=24000:cl=mono", "-t", str(sec), "-c:a", "pcm_s16le", str(out_wav)],
        check=True,
    )


async def main():
    pages = json.loads(SCRIPT.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    ssl_ctx = make_ssl()
    manifest_pages = []

    for p in pages:
        num = int(p["page"])
        paras = [clean(t) for t in p["paragraphs"]]
        title = clean(p.get("spoken_title", ""))  # 每计首计页均可念计名标题

        # 段间缓冲：把每段结尾的句末标点（。？！）改为逗号，让 TTS 用短停顿连读，
        # 消除长静音顿挫；最后一段保留原标点作收尾。
        def soften(s: str) -> str:
            s = s.rstrip()
            if s and s[-1] in "。！？":
                return s[:-1] + "，"
            return s
        joined = "".join(soften(t) if i < len(paras) - 1 else t for i, t in enumerate(paras))

        raw = OUT / f"_raw_p{num:02d}.mp3"
        await synth(joined, raw)
        body_dur = duration(raw)

        # —— 标题与正文分开处理：正文单独做静音压缩，标题原样保留，避免被滤镜吃掉 ——
        title_dur = 0.0
        title_wav = None
        if title:
            t_raw = OUT / f"_title_p{num:02d}.mp3"
            await synth(title, t_raw)
            title_dur = duration(t_raw)
            title_wav = OUT / f"_title_p{num:02d}.wav"
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", str(t_raw), "-ar", "24000", "-ac", "1",
                 "-c:a", "pcm_s16le", str(title_wav)], check=True)

        # 正文单独压缩残留长停顿
        body_comp = OUT / f"_bodycomp_p{num:02d}.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-ar", "24000", "-ac", "1",
             "-af", "silenceremove=start_periods=0:start_duration=0:start_threshold=-42dB:stop_periods=-1:stop_duration=0.40:stop_threshold=-42dB",
             "-c:a", "pcm_s16le", str(body_comp)], check=True)
        body_dur = duration(body_comp)

        # 段落高亮：基于压缩后正文时长 + 标题偏移
        cursor = LEAD + (title_dur + TITLE_GAP if title else 0)
        lens = [max(1, len(t)) for t in paras]
        total_len = sum(lens)
        para_starts = []
        acc = 0
        for ln in lens:
            para_starts.append(round(cursor + body_dur * (acc / total_len), 3))
            acc += ln

        parts = []
        lead_wav = OUT / f"_lead_p{num:02d}.wav"
        add_silence(LEAD, lead_wav)
        parts.append(lead_wav)
        if title_wav:
            parts.append(title_wav)
            gap_wav = OUT / f"_gap_p{num:02d}.wav"
            add_silence(TITLE_GAP, gap_wav)
            parts.append(gap_wav)
        parts.append(body_comp)

        concat = OUT / f"_list_p{num:02d}.txt"
        concat.write_text("\n".join(f"file '{x.resolve()}'" for x in parts) + "\n", encoding="utf-8")
        out_mp3 = OUT / f"page{num:02d}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat),
             "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
             "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)], check=True,
        )
        final_dur = round(duration(out_mp3), 3)
        print(f"page{num:02d}.mp3 {final_dur}s paraStarts={para_starts}")
        manifest_pages.append({
            "page": num,
            "file": f"./assets/audio/page{num:02d}.mp3",
            "durationSec": final_dur,
            "paraStartsSec": para_starts,
        })

    (OUT / "manifest.json").write_text(
        json.dumps({"engine": "edge-tts-fluid", "voice": VOICE, "pages": manifest_pages},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    # 清理临时文件
    for f in OUT.glob("_*.mp3"): f.unlink()
    for f in OUT.glob("_*.wav"): f.unlink()
    for f in OUT.glob("_*.txt"): f.unlink()
    print("Done. total", round(sum(p["durationSec"] for p in manifest_pages), 1), "s")


if __name__ == "__main__":
    asyncio.run(main())
