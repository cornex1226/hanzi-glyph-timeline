# -*- coding: utf-8 -*-
"""Extract 上古音 / 《说文》 / 康熙 relevant bits from zdic.net saved pages."""
import re, html

FILES = [("女", "zdic_nv.html"), ("子", "zdic_zi.html"), ("父", "zdic_fu.html"), ("母", "zdic_mu.html"), ("家", "zdic_jia.html")]
out = []
for zi, fn in FILES:
    src = open(fn, encoding="utf-8", errors="replace").read()
    out.append("=" * 18 + " " + zi + " " + "=" * 18)
    # strip scripts/styles
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", src, flags=re.S)
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"</(p|div|li|tr|h\d)>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t\u3000]+", " ", s)
    lines = [ln.strip() for ln in s.split("\n")]
    lines = [ln for ln in lines if ln]
    txt = "\n".join(lines)
    # find windows of interest
    for key in ["上古音", "說文解字", "说文解字", "康熙字典", "段注", "各家"]:
        for m in re.finditer(key, txt):
            seg = txt[max(0, m.start() - 120): m.start() + 700]
            out.append("--- [%s] ---\n%s\n" % (key, seg))
            break
    out.append("")
open("zdic_extract.txt", "w", encoding="utf-8").write("\n".join(out))
print("ok")
