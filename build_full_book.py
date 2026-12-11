# -*- coding: utf-8 -*-
"""从 book_data.py 生成完整 108 页绘本数据与旁白脚本。"""
import json
from pathlib import Path
from book_data import STRATAGEMS

ROOT = Path(__file__).parent

# 校验：36 计、每计 3 页、每页 3 段
assert len(STRATAGEMS) == 36, f"计数量 {len(STRATAGEMS)}"
for s in STRATAGEMS:
    assert len(s['pages']) == 3, f"计{s['n']}页数错误"
    for pg in s['pages']:
        n = len(''.join(pg['paras']))
        assert 60 <= n <= 150, f"计{s['n']}页字数 {n}"

SET_COLORS = {
    '胜战计': '#b63b2a', '敌战计': '#c27a2c', '攻战计': '#7b6a3a',
    '混战计': '#4f7a55', '并战计': '#4a6b86', '败战计': '#7a5570',
}
SET_ORDER = ['胜战计', '敌战计', '攻战计', '混战计', '并战计', '败战计']
LIGHTING = {'river':'morning','siege':'day','emptycity':'twilight','battle':'day',
            'camp':'warm','city':'warm','mountain':'warm','palace':'warm','night':'twilight'}
GROUND = {'river':0,'siege':1,'emptycity':3,'battle':1,'camp':1,
          'city':5,'mountain':2,'palace':4,'night':3}

def jsstr(x):
    return "'" + str(x).replace("\\", "\\\\").replace("'", "\\'").replace("\n", "") + "'"

# ── 生成 CATALOG ──
cat_lines = ["export const CATALOG = ["]
for setname in SET_ORDER:
    items = [s for s in STRATAGEMS if s['set'] == setname]
    cat_lines.append(f"  {{ set: '{setname}', color: '{SET_COLORS[setname]}', items: [")
    for s in items:
        cat_lines.append(f"    {{ n: {s['n']}, name: {jsstr(s['name'])}, source: {jsstr(s['source'])}, ready: true }},")
    cat_lines.append("  ]},")
cat_lines.append("];")
catalog_js = "\n".join(cat_lines)

# ── 生成 BOOK_PAGES（108 页）──
page_lines = []
page_no = 0
page_to_strat = []
for s in STRATAGEMS:
    for step, pg in enumerate(s['pages'], 1):
        page_no += 1
        page_to_strat.append(s['n'])
        scene = pg['scene']
        chapter_text = f"第{s['n']}计 · {s['name']}"
        page_lines.append("  {")
        page_lines.append(f"    page: {page_no}, chapter: {jsstr(chapter_text)}, stratagem: {s['n']}, step: {step},")
        page_lines.append(f"    groundId: {GROUND[scene]}, lighting: '{LIGHTING[scene]}', title: {jsstr(pg['title'])}, scene: '{scene}',")
        page_lines.append("    paragraphs: [")
        for para in pg['paras']:
            page_lines.append(f"      {jsstr(para)},")
        page_lines.append("    ],")
        page_lines.append(f"    paraStartsSec: [0, 1, 2],  // 待旁白实测回填")
        if 'footnote' in pg:
            page_lines.append(f"    footnote: {jsstr(pg['footnote'])},")
        # 每计首计页念标题
        spoken = f"第{s['n']}计，{s['name']}。" if step == 1 and s['n'] != 1 else None
        if s['n'] == 1 and step == 1:
            spoken = "三十六计，儿童立体绘本。第一计，瞒天过海。"
        audio = f"./assets/audio/page{page_no:02d}.mp3"
        if spoken:
            page_lines.append(f"    spokenTitle: {jsstr(spoken)},")
        page_lines.append(f"    audio: '{audio}',")
        page_lines.append("  },")

meta = """export const BOOK_META = {
  title: '三十六计 · 儿童3D绘本',
  seal: '计',
  footnote: '本绘本据《三十六计》原典及按语战例编写，典故均有所本；按语未列战例者采用正史并注明。',
  defaultTheme: 'xuan-classic',
};
"""
head = "// 《三十六计》3D 立体有声绘本 · 完整 36 计数据（自动生成，勿手改）\n"
title_map = "export const STRATAGEM_TITLE = {" + ",".join(f"{s['n']}:{jsstr(s['name'])}" for s in STRATAGEMS) + "};\n"
page_map = "export const PAGE_TO_STRATAGEM = [" + ",".join(map(str, page_to_strat)) + "];\n"
body = head + meta + "\n" + catalog_js + "\n\n" + title_map + "\n" + page_map + "\nexport const BOOK_PAGES = [\n" + "\n".join(page_lines) + "\n];\n"
(ROOT / 'story-data.js').write_text(body, encoding='utf-8')
print(f"story-data.js 生成：{page_no} 页")

# ── 生成旁白脚本 ──
narr = []
page_no = 0
for s in STRATAGEMS:
    for step, pg in enumerate(s['pages'], 1):
        page_no += 1
        rec = {"page": page_no, "paragraphs": pg['paras']}
        if step == 1:
            if s['n'] == 1:
                rec["spoken_title"] = "三十六计，儿童立体绘本。第一计，瞒天过海。"
            else:
                rec["spoken_title"] = f"第{s['n']}计，{s['name']}。"
        narr.append(rec)
(ROOT / 'narration_script.json').write_text(json.dumps(narr, ensure_ascii=False, indent=2), encoding='utf-8')
print(f"narration_script.json 生成：{len(narr)} 页")
