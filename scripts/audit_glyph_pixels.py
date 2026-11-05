# -*- coding: utf-8 -*-
"""体检：找出「整张几乎全是同一种颜色」的字形图 —— 这类图多半是渲染/转换失败。

判据（对 PNG 字形图）：
  · 近黑占比 ≥ 0.90            → 整张黑（字与底同色，等于没图）
  · 唯一色占比 ≥ 0.995         → 纯色块
用法：python scripts/audit_glyph_pixels.py [--all]
      --all 连 SVG 也一并统计（SVG 不算像素，跳过）
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLYPHS = os.path.join(ROOT, "docs", "glyphs")


def stats(path):
    im = Image.open(path)
    im.load()
    if im.mode in ("RGBA", "LA"):
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    im = im.resize((64, 64))
    px = list(im.getdata())
    n = len(px)
    dark = sum(1 for r, g, b in px if r < 40 and g < 40 and b < 40)
    light = sum(1 for r, g, b in px if r > 240 and g > 240 and b > 240)
    from collections import Counter
    top = Counter(px).most_common(1)[0][1]
    return dark / n, light / n, top / n


def main():
    bad, checked = [], 0
    for dp, _dn, fn in os.walk(GLYPHS):
        for f in sorted(fn):
            if not f.lower().endswith((".png", ".jpg", ".jpeg")):
                continue
            p = os.path.join(dp, f)
            checked += 1
            try:
                dark, light, top = stats(p)
            except Exception as exc:                             # noqa: BLE001
                bad.append((os.path.relpath(p, ROOT), "读取失败 %s" % exc, 0))
                continue
            if dark >= 0.90 or top >= 0.995:
                bad.append((os.path.relpath(p, ROOT),
                            "近黑 %.2f / 主色 %.3f / 文件 %d B" % (dark, top, os.path.getsize(p)),
                            os.path.getsize(p)))
    print("扫描 %d 张，可疑 %d 张" % (checked, len(bad)))
    for rel, why, _sz in bad:
        print("  · %-52s %s" % (rel, why))


if __name__ == "__main__":
    main()
