# -*- coding: utf-8 -*-
"""Extract 字形字例 lists (甲骨/金文/簡帛/小篆) with their tooltip labels from CUHK lexi-mf HTML."""
import re, html, sys

FILES = [("女", "nv.html"), ("子", "zi_cuhk.html"), ("父", "fu.html"), ("母", "mu.html"), ("家", "jia.html")]

out = []
for zi, fn in FILES:
    src = open(fn, encoding="utf-8", errors="replace").read()
    out.append("=" * 20 + " " + zi + " " + "=" * 20)
    # each <td><img src='X' ... onmouseover="mouseoverlayer(1, 'LABEL')" ...
    pat = re.compile(r"<img src='([^']+)'[^>]*?onmouseover=\"mouseoverlayer\(1, '((?:[^'\\]|\\.)*)'\)\"")
    for m in pat.finditer(src):
        url, label = m.group(1), m.group(2)
        label = label.replace("<br/>", " | ").replace("<br>", " | ")
        label = re.sub(r"<[^>]+>", "", label)
        label = html.unescape(label).strip()
        label = re.sub(r"\s+", " ", label)
        out.append("  %-70s  %s" % (label, url))
    out.append("")
open("cuhk_imgs.txt", "w", encoding="utf-8").write("\n".join(out))
print("lines:", len(out))
