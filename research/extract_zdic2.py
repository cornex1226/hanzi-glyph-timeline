# -*- coding: utf-8 -*-
"""Extract "各书体字形实例" blocks (all subcategories) from zdic saved pages."""
import re, html

FILES = [("女", "zdic_nv.html"), ("子", "zdic_zi.html"), ("父", "zdic_fu.html"), ("母", "zdic_mu.html"), ("家", "zdic_jia.html")]
out = []
for zi, fn in FILES:
    src = open(fn, encoding="utf-8", errors="replace").read()
    out.append("=" * 18 + " " + zi + " " + "=" * 18)
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", src, flags=re.S)
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"</(p|div|li|tr|h\d|dt|dd)>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t\u3000]+", " ", s)
    lines = [ln.strip() for ln in s.split("\n") if ln.strip()]
    txt = "\n".join(lines)
    i = txt.find("各书体字形实例")
    j = txt.find("反馈", i)
    out.append(txt[i:j if j > 0 else i + 2500])
    out.append("")
open("zdic_shapes.txt", "w", encoding="utf-8").write("\n".join(out))
print("ok")
