"""Extract grid cells from a paper-textured sprite sheet with a near-white background.

Uses border-connected flood fill so white details INSIDE characters (eyes, sleeves)
are preserved. Adds a warm hand-cut cardstock rim like the studio's cardstock style.
"""
import json
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


def is_bg_like(arr, y, x):
    r, g, b = arr[y, x]
    mx, mn = max(r, g, b), min(r, g, b)
    return mn > 205 and (mx - mn) < 42


def extract_cell(cell: Image.Image) -> Image.Image:
    rgba = np.array(cell.convert("RGBA"), dtype=np.uint8)
    rgb = rgba[:, :, :3].astype(np.int16)
    h, w = rgb.shape[:2]

    # flood fill from all border pixels that look like paper background
    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if not visited[y, x] and is_bg_like(rgb, y, x):
                visited[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if not visited[y, x] and is_bg_like(rgb, y, x):
                visited[y, x] = True
                q.append((y, x))

    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg_like(rgb, ny, nx):
                visited[ny, nx] = True
                q.append((ny, nx))

    alpha = np.where(visited, 0, 255).astype(np.uint8)
    # soften the silhouette edge slightly, then harden very faint noise
    a_img = Image.fromarray(alpha).filter(ImageFilter.GaussianBlur(0.8))
    a = np.array(a_img)
    a[a < 26] = 0
    a[a > 230] = 255
    rgba[:, :, 3] = a

    out = Image.fromarray(rgba, "RGBA")
    # trim transparent margins
    bbox = out.getbbox()
    if bbox:
        out = out.crop(bbox)
    return out


def add_paper_rim(sp: Image.Image, rim=5, color=(247, 240, 224, 255)) -> Image.Image:
    a = sp.getchannel("A")
    dilated = a.filter(ImageFilter.MaxFilter(rim * 2 + 1))
    rim_layer = Image.new("RGBA", sp.size, color)
    rim_layer.putalpha(Image.fromarray(np.maximum(0, np.array(dilated, dtype=np.int16) - np.array(a, dtype=np.int16)).astype(np.uint8)))
    out = Image.alpha_composite(rim_layer, sp)
    return out


def main():
    sheet = Path(sys.argv[1])
    out_dir = Path(sys.argv[2])
    keys = sys.argv[3:]
    out_dir.mkdir(parents=True, exist_ok=True)
    im = Image.open(sheet).convert("RGB")
    rows, cols = 3, 3
    cw, ch = im.width // cols, im.height // rows
    manifest_path = out_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    qa = Image.new("RGB", (cols * 180, rows * 220), (222, 214, 198))
    from PIL import ImageDraw
    dr = ImageDraw.Draw(qa)
    for i, key in enumerate(keys):
        r, c = divmod(i, cols)
        cell = im.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch))
        sp = extract_cell(cell)
        sp.thumbnail((360, 400))
        sp = add_paper_rim(sp, rim=4)
        p = out_dir / f"{key}.png"
        sp.save(p)
        manifest[key] = {"file": f"./assets/sprites/{key}.png", "width": sp.width, "height": sp.height}
        thumb = sp.copy()
        thumb.thumbnail((160, 190))
        qa.paste(thumb, (c * 180 + 10, r * 220 + 25), thumb)
        dr.text((c * 180 + 10, r * 220 + 6), key, fill=(60, 40, 20))
        print(f"extracted {key}.png {sp.size}")
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    qa.save(out_dir / "_qa_grid.png")
    print("manifest + QA written")


if __name__ == "__main__":
    main()
