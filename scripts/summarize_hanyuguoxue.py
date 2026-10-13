#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""汇总 research/hanyuguoxue_zixing.json，按字体/载体分组。

输出 research/hanyuguoxue_summary.md
"""
import collections
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "research", "hanyuguoxue_zixing.json")
OUT = os.path.join(ROOT, "research", "hanyuguoxue_summary.md")

ORDER = ["甲骨文", "金文", "篆书", "玉书", "简", "帛", "石经", "传抄",
         "印刷字体", "隶书", "楷书", "其他"]

with open(SRC, encoding="utf-8") as fh:
    data = json.load(fh)

lines = ["# 汉语国学「字源字形」按载体汇总", ""]
global_styles = collections.Counter()

for char, blob in data.items():
    rows = blob["rows"]
    if not rows:
        continue
    by_style = collections.defaultdict(list)
    for r in rows:
        by_style[r["style"]].append("%s·%s" % (r["period"], r["source"]) if r["source"] else r["period"])
        global_styles[r["style"]] += 1
    lines.append("## %s（共 %d 条）" % (char, len(rows)))
    lines.append("")
    for style in sorted(by_style, key=lambda s: (ORDER.index(s) if s in ORDER else 99, s)):
        items = by_style[style]
        lines.append("- **%s**（%d）：%s" % (style, len(items), "、".join(items)))
    lines.append("")

lines.append("## 全库字体/载体计数")
lines.append("")
for style, n in global_styles.most_common():
    lines.append("- %s：%d" % (style, n))
lines.append("")

with open(OUT, "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))
print("->", OUT)

# 打印含「石经」/「汉 简」/「隶」/「碑」的记录
print("\n=== 石经 / 汉简 / 碑刻 类记录 ===")
for char, blob in data.items():
    for r in blob["rows"]:
        s = r["style"] + r["source"] + r["period"]
        if any(k in s for k in ("石经", "碑", "隶", "楷")):
            print("  %s | %s | %s | %s" % (char, r["period"], r["style"], r["source"]))
