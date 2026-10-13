# -*- coding: utf-8 -*-
"""Extract 形義通解 block from CUHK lexi-mf saved HTML files (plain text)."""
import re, sys, html

FILES = [
    ("女", "nv.html", 1360),
    ("父", "fu.html", 1390),
    ("母", "mu.html", 1348),
    ("家", "jia.html", 1373),
]

for zi, fn, ln in FILES:
    with open(fn, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    seg = "".join(lines[ln - 1: ln + 14])
    seg = re.sub(r"<script.*?</script>", "", seg, flags=re.S)
    seg = re.sub(r"<[^>]+>", "", seg)
    seg = html.unescape(seg)
    seg = re.sub(r"[ \t]+", " ", seg)
    seg = re.sub(r"\n\s*\n+", "\n", seg)
    print("=" * 20, zi, "=" * 20)
    print(seg.strip()[:3500])
    print()
