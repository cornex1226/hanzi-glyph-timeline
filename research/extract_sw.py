# -*- coding: utf-8 -*-
"""Extract 《說文》 正篆 head + explanation + page from CUHK lexi-mf HTML."""
import re, html

FILES = [("女", "nv.html"), ("子", "zi_cuhk.html"), ("父", "fu.html"), ("母", "mu.html"), ("家", "jia.html")]
out = []
for zi, fn in FILES:
    src = open(fn, encoding="utf-8", errors="replace").read()
    m = re.search(r'<table id="shuoWenTable">(.*?)</table>', src, re.S)
    out.append("=" * 15 + " " + zi + " " + "=" * 15)
    if not m:
        out.append("  [shuoWenTable NOT FOUND]")
        continue
    blk = m.group(1)
    tds = re.findall(r"<td[^>]*>(.*?)</td>", blk, re.S)
    for td in tds:
        t = re.sub(r"<[^>]+>", "", td)
        t = html.unescape(t)
        t = re.sub(r"[ \t]+", " ", t).strip()
        if t:
            out.append("  " + t.replace("\n", " "))
    out.append("")
open("cuhk_shuowen.txt", "w", encoding="utf-8").write("\n".join(out))
print("ok")
