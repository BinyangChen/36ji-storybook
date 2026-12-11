"""Adaptive chroma-less sprite sheet extractor.

Samples the paper background color from the sheet corners and flood-fills from
cell borders, removing any connected region close to that background color.
Keeps interior light details (eyes, white cloth) because they are not connected
to the border. Works for plain, textured or slightly tinted paper backgrounds.
"""
import json
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def sample_bg(rgb, h, w):
    pts = np.concatenate([
        rgb[:12, :12].reshape(-1, 3), rgb[:12, -12:].reshape(-1, 3),
        rgb[-12:, :12].reshape(-1, 3), rgb[-12:, -12:].reshape(-1, 3),
    ], axis=0)
    return np.median(pts, axis=0)


def extract_cell(cell_img, bg, tol=48, feather_rim=4):
    rgba = np.array(cell_img.convert("RGBA"), dtype=np.uint8)
    rgb = rgba[:, :, :3].astype(np.int16)
    h, w = rgb.shape[:2]
    dist = np.sqrt(((rgb - bg) ** 2).sum(axis=2))

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if not visited[y, x] and dist[y, x] < tol:
                visited[y, x] = True; q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if not visited[y, x] and dist[y, x] < tol:
                visited[y, x] = True; q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and dist[ny, nx] < tol:
                visited[ny, nx] = True; q.append((ny, nx))

    alpha = np.where(visited, 0, 255).astype(np.uint8)
    a = np.array(Image.fromarray(alpha).filter(ImageFilter.GaussianBlur(0.7)))
    a[a < 30] = 0; a[a > 225] = 255
    rgba[:, :, 3] = a
    out = Image.fromarray(rgba, "RGBA")
    bbox = out.getbbox()
    if bbox: out = out.crop(bbox)
    # warm hand-cut paper rim
    if feather_rim > 0:
        av = out.getchannel("A")
        dil = av.filter(ImageFilter.MaxFilter(feather_rim * 2 + 1))
        rim = Image.new("RGBA", out.size, (247, 240, 224, 255))
        rim.putalpha(Image.fromarray(np.clip(np.array(dil, np.int16) - np.array(av, np.int16), 0, 255).astype(np.uint8)))
        out = Image.alpha_composite(rim, out)
    return out


def main():
    sheet, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    keys = sys.argv[3:]
    rows, cols = 3, 3
    out_dir.mkdir(parents=True, exist_ok=True)
    im = Image.open(sheet).convert("RGB")
    cw, ch = im.width // cols, im.height // rows
    bg = sample_bg(np.array(im, dtype=np.int16), im.height, im.width)
    print("bg sample:", bg.tolist())
    mp = out_dir / "manifest.json"
    manifest = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
    qa = Image.new("RGB", (cols * 180, rows * 210), (224, 218, 204))
    dr = ImageDraw.Draw(qa)
    for i, key in enumerate(keys):
        r, c = divmod(i, cols)
        cell = im.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch))
        sp = extract_cell(cell, bg)
        sp.save(out_dir / f"{key}.png")
        manifest[key] = {"file": f"./assets/sprites/{key}.png", "width": sp.width, "height": sp.height}
        th = sp.copy(); th.thumbnail((160, 180))
        qa.paste(th, (c * 180 + 10, r * 210 + 22), th)
        dr.text((c * 180 + 10, r * 210 + 5), key, fill=(60, 40, 20))
        print(f"  {key}: {sp.size}")
    mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    qa.save(out_dir / "_qa_props.png")
    print("done")


if __name__ == "__main__":
    main()
