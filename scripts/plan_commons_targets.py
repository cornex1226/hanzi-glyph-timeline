#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 Commons ACC 目标文件清单（不需要网络）。

数据来源：
  1. docs/data/commons_inventory.json —— 早期用 aiprefix=<单字> 枚举的原始结果
     （每个字的前缀命中，含大量无关文件，需按 `<字>-<阶段>` 过滤）
  2. docs/data/acc_extra.json —— 手工补充的正体字条目（學/從/雲/華 等），
     来自《汉字字形资源调研报告》实测结论

输出：docs/data/acc_targets.json
  [{ "target": 目标字, "prefix": 前缀字, "file": 文件名,
     "stage_key": ..., "variant": ... }, ...]

注意：ACC 图像是依字编重绘的**摹写**，不是文物。
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "docs", "data")
OLD_INVENTORY = os.path.join(DATA, "commons_inventory.json")
EXTRA = os.path.join(DATA, "acc_extra.json")
OUT = os.path.join(DATA, "acc_targets.json")

TARGETS = ["金", "木", "水", "火", "土", "雷", "云", "人", "从", "草", "花",
           "孝", "学"]
# 目标字 -> 可能出现在文件名里的前缀字（简/繁）
PREFIXES = {
    "云": ["云", "雲"],
    "从": ["从", "從"],
    "花": ["花", "華"],
    "学": ["学", "學"],
}
STAGE_KEYS = {
    "oracle", "bronze", "seal", "bigseal", "slip", "silk", "clerical",
    "hanjian", "kaishu", "kai", "mingti",
}
SKIP = {"bw", "red", "jbw", "jbw2", "sheng", "zhuan", "trad", "simp",
        "base", "PRC", "roc", "jred", "壹"}


def parse_suffix(filename, prefix_char):
    stem = filename.rsplit(".", 1)[0]
    if not stem.startswith(prefix_char + "-"):
        return None
    rest = stem[len(prefix_char) + 1:]
    if not rest:
        return None
    parts = rest.split("-")
    return parts[0], ("-".join(parts[1:]) if len(parts) > 1 else "")


def main():
    rows = []
    seen = set()

    def add(target, prefix, name):
        if name in seen:
            return
        parsed = parse_suffix(name, prefix)
        if not parsed:
            return
        key, variant = parsed
        if key not in STAGE_KEYS or key in SKIP:
            return
        seen.add(name)
        rows.append({"target": target, "prefix": prefix, "file": name,
                     "stage_key": key, "variant": variant or "1"})

    if os.path.exists(OLD_INVENTORY):
        with open(OLD_INVENTORY, encoding="utf-8") as fh:
            inv = json.load(fh)
        for char in TARGETS:
            for name in inv.get(char, []):
                if name.lower().endswith((".svg", ".png", ".jpg", ".jpeg")):
                    add(char, char, name)
    else:
        print("[WARN] 缺少 %s" % OLD_INVENTORY, file=sys.stderr)

    if os.path.exists(EXTRA):
        with open(EXTRA, encoding="utf-8") as fh:
            extra = json.load(fh)
        for item in extra:
            add(item["target"], item["prefix"], item["file"])
        print("[补充] 读入 %s（%d 条）" % (EXTRA, len(extra)))
    else:
        print("[提示] 无 %s，仅用旧枚举结果" % EXTRA)

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=2)

    print("[完成] %s -> %d 个目标文件" % (OUT, len(rows)))
    by = {}
    for r in rows:
        by.setdefault(r["target"], []).append(r["stage_key"] +
                                              ("" if r["variant"] == "1"
                                               else "-" + r["variant"]))
    for t in TARGETS:
        print("  %s : %s" % (t, ", ".join(sorted(set(by.get(t, [])))) or "（无）"))
    miss = [t for t in TARGETS if t not in by]
    print("[完全无图] %s" % ("、".join(miss) if miss else "（无）"))


if __name__ == "__main__":
    main()
