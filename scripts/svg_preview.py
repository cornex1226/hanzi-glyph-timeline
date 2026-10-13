# -*- coding: utf-8 -*-
"""把汉典 zdic 的字形 SVG 粗略栅格化成预览 PNG，用于人工抽查。

这些 SVG 是从字库导出的字形轮廓（全相对指令 m/c/l/h/v/s/z），本脚本用一个
极简解析器把它们展平成折线再画出来——精度够看形状，不追求与原图逐像素一致。

用法：
  python scripts/svg_preview.py out.png "docs/glyphs_zdic/oracle/雷-jiaguwen-43_EA85.svg" ...
"""

import os
import re
import sys

from PIL import Image, ImageDraw

NUM = re.compile(r"-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
PAINT = "#111111"


def parse_path(d):
    """返回若干条折线（list of list of (x, y)）。"""
    tokens = re.findall(r"([MmLlHhVvCcSsQqTtZz])|(-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)", d)
    seq = [(a or b) for a, b in tokens]
    subs, cur, start = [], [], (0.0, 0.0)
    pos = (0.0, 0.0)
    prev_ctrl = None
    i = 0
    cmd = None
    while i < len(seq):
        tok = seq[i]
        if re.match(r"[A-Za-z]", tok):
            cmd = tok
            i += 1
            if cmd in "Zz":
                if cur:
                    cur.append(start)
                    subs.append(cur)
                    cur = []
                pos = start
                prev_ctrl = None
            continue
        if cmd is None:
            i += 1
            continue
        rel = cmd.islower()
        c = cmd.upper()

        def num():
            nonlocal i
            v = float(seq[i])
            i += 1
            return v

        def pt():
            nonlocal pos
            x, y = num(), num()
            if rel:
                x, y = pos[0] + x, pos[1] + y
            return (x, y)

        if c == "M":
            p = pt()
            if cur:
                subs.append(cur)
            cur = [p]
            pos = start = p
            prev_ctrl = None
            cmd = "l" if rel else "L"
        elif c == "L":
            p = pt()
            cur.append(p)
            pos = p
            prev_ctrl = None
        elif c == "H":
            x = num()
            if rel:
                x += pos[0]
            pos = (x, pos[1])
            cur.append(pos)
            prev_ctrl = None
        elif c == "V":
            y = num()
            if rel:
                y += pos[1]
            pos = (pos[0], y)
            cur.append(pos)
            prev_ctrl = None
        elif c == "C":
            p1, p2, p3 = pt(), pt(), pt()
            for k in range(1, 13):
                t = k / 12.0
                mt = 1 - t
                x = (mt ** 3 * pos[0] + 3 * mt * mt * t * p1[0]
                     + 3 * mt * t * t * p2[0] + t ** 3 * p3[0])
                y = (mt ** 3 * pos[1] + 3 * mt * mt * t * p1[1]
                     + 3 * mt * t * t * p2[1] + t ** 3 * p3[1])
                cur.append((x, y))
            prev_ctrl = p2
            pos = p3
        elif c == "S":
            p2, p3 = pt(), pt()
            if prev_ctrl:
                p1 = (2 * pos[0] - prev_ctrl[0], 2 * pos[1] - prev_ctrl[1])
            else:
                p1 = pos
            for k in range(1, 13):
                t = k / 12.0
                mt = 1 - t
                x = (mt ** 3 * pos[0] + 3 * mt * mt * t * p1[0]
                     + 3 * mt * t * t * p2[0] + t ** 3 * p3[0])
                y = (mt ** 3 * pos[1] + 3 * mt * mt * t * p1[1]
                     + 3 * mt * t * t * p2[1] + t ** 3 * p3[1])
                cur.append((x, y))
            prev_ctrl = p2
            pos = p3
        else:  # 未支持的指令：跳过它的参数，避免死循环
            i += 1
    if cur:
        subs.append(cur)
    return subs


def svg_paths(path):
    import xml.etree.ElementTree as ET
    root = ET.parse(path).getroot()
    ds = [el.get("d") for el in root.iter()
          if el.tag.split("}")[-1] == "path" and el.get("d")]
    vb = root.get("viewBox") or "0 0 400 400"
    x0, y0, w, h = [float(v) for v in vb.replace(",", " ").split()]
    subs = []
    for d in ds:
        subs.extend(parse_path(d))
    return subs, (x0, y0, w, h)


def main():
    out = sys.argv[1]
    files = sys.argv[2:]
    cell = 220
    cols = min(5, len(files))
    rows = (len(files) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * cell, rows * cell), "white")
    dr = ImageDraw.Draw(canvas)
    for idx, f in enumerate(files):
        subs, (x0, y0, w, h) = svg_paths(f)
        cx, cy = (idx % cols) * cell, (idx // cols) * cell
        sc = cell / max(w, h)
        for line in subs:
            if len(line) < 2:
                continue
            pts = [((x - x0) * sc + cx, (y - y0) * sc + cy) for x, y in line]
            dr.line(pts, fill=PAINT, width=1)
        dr.rectangle([cx, cy, cx + cell - 1, cy + cell - 1], outline="#bbbbbb")
    canvas.save(out)
    print("saved", out, canvas.size, "cells", len(files))


if __name__ == "__main__":
    main()
