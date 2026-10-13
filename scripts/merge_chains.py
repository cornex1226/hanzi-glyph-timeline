#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把第一批 13 字与第二批 40 字的证据链合并成 docs/data/evidence_chain.json（53 字）。

输入
  docs/data/_chain_first13.json          第一批 13 字（首次运行时自动从 evidence_chain.json 留档）
  docs/data/evidence_chain_extra40.json  第二批 40 字（scripts/assemble_extra40.py 产出）
  docs/data/commons_glyphs.json          图片清单（用于重算 glyph_source.counts）
输出
  docs/data/evidence_chain.json          53 字（原地替换；幂等，可反复运行）

用法
  python scripts/merge_chains.py --dry-run   # 只报告，不写
  python scripts/merge_chains.py             # 写出

注意
  · 本脚本只合并「第一批 + 第二批」，不含汉典 zdic。合并后必须接着跑
    `python scripts/merge_zdic_into_chain.py` 把 zdic 填进去，
    最后跑 `python scripts/split_chain.py` 重建 docs/data/chain/。
  · docs/ 对受限进程只读，本脚本要用放宽权限运行。
"""

import argparse
import collections
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "docs", "data")
CHAIN = os.path.join(DATA, "evidence_chain.json")
FIRST13 = os.path.join(DATA, "_chain_first13.json")
EXTRA40 = os.path.join(DATA, "evidence_chain_extra40.json")
COMMONS = os.path.join(DATA, "commons_glyphs.json")

FIRST13_N = 13
TOTAL_N = 53


def merge_map(a, b):
    """合并两个 dict-of-list（或一般 dict）。"""
    out = dict(a or {})
    for k, v in (b or {}).items():
        if k in out and isinstance(out[k], list) and isinstance(v, list):
            out[k] = out[k] + [x for x in v if x not in out[k]]
        elif k in out and isinstance(out[k], (int, float)) and isinstance(v, (int, float)):
            out[k] = max(out[k], v)
        else:
            out[k] = v
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    chain = json.load(open(CHAIN, encoding="utf-8"))
    n_now = len(chain.get("chars") or [])

    if not os.path.exists(FIRST13):
        if n_now != FIRST13_N:
            sys.exit("evidence_chain.json 现有 %d 字，且 %s 不存在 —— 无法确定第一批 13 字，"
                     "请人工确认后再跑。" % (n_now, FIRST13))
        with open(FIRST13, "w", encoding="utf-8") as fh:
            json.dump(chain, fh, ensure_ascii=False, indent=2)
        print("[留档] 第一批 %d 字已写入 %s" % (n_now, FIRST13))
    first = json.load(open(FIRST13, encoding="utf-8"))
    extra = json.load(open(EXTRA40, encoding="utf-8"))

    c1 = [c["char"] for c in first["chars"]]
    c2 = [c["char"] for c in extra["chars"]]
    over = [c for c in c2 if c in c1]
    if over:
        sys.exit("两批字表有重叠：%s" % "".join(over))
    if len(c1) != FIRST13_N or len(c2) != TOTAL_N - FIRST13_N:
        sys.exit("字表数量不对：第一批 %d 字、第二批 %d 字" % (len(c1), len(c2)))
    print("[字表] 第一批 %d 字：%s" % (len(c1), "".join(c1)))
    print("[字表] 第二批 %d 字：%s" % (len(c2), "".join(c2)))
    print("[字表] 合计 %d 字" % (len(c1) + len(c2)))

    base = {k: v for k, v in first.items() if k != "chars"}
    extra_meta = {k: v for k, v in extra.items() if k != "chars"}

    merged = dict(base)
    merged["generated_by"] = "第一批 13 字 ＋ 第二批 40 字合并（scripts/merge_chains.py）"
    merged["generated_from"] = list(dict.fromkeys(
        (base.get("generated_from") or []) + (extra_meta.get("generated_from") or [])))
    merged["companion_markdown"] = base.get("companion_markdown") or "docs/证据链总表.md"
    merged["known_conflicts"] = list(base.get("known_conflicts") or []) + [
        x for x in (extra_meta.get("known_conflicts") or [])
        if (x.get("topic") if isinstance(x, dict) else x)
        not in {(y.get("topic") if isinstance(y, dict) else y) for y in (base.get("known_conflicts") or [])}]
    merged["zdic_conflicts"] = []          # 由 merge_zdic_into_chain.py 重填
    merged["unverified_summary_sources"] = merge_map(
        base.get("unverified_summary_sources"), extra_meta.get("unverified_summary_sources"))
    if isinstance(base.get("duplicate_files"), dict) or isinstance(extra_meta.get("duplicate_files"), dict):
        merged["duplicate_files"] = merge_map(base.get("duplicate_files"), extra_meta.get("duplicate_files"))
    merged["chars"] = list(first["chars"]) + list(extra["chars"])
    merged["chain_layout"] = None          # 由 split_chain.py 重填

    # 重算第一图集（Commons）的统计，避免沿用只有 13 字时的旧数字
    if os.path.exists(COMMONS):
        recs = json.load(open(COMMONS, encoding="utf-8"))["records"]
        gs = dict(merged.get("glyph_source") or {})
        gs["counts"] = {
            "records": len(recs),
            "chars": len({r["char"] for r in recs}),
            "distinct_bitmap_files": len({(r.get("local_file") or "").lower() for r in recs}),
            "per_stage": dict(sorted(collections.Counter(r["stage_key"] for r in recs).items())),
            "license_summary": dict(collections.Counter(r.get("license") for r in recs)),
        }
        merged["glyph_source"] = gs
        print("[统计] Commons 图 %d 张、覆盖 %d 字、互异位图 %d 个"
              % (gs["counts"]["records"], gs["counts"]["chars"], gs["counts"]["distinct_bitmap_files"]))

    print("\n%-4s %-6s %-6s %-8s %s" % ("字", "Commons", "汉典", "有图期", "缺环期"))
    for c in merged["chars"]:
        gi = sum(len(g["glyph_images"]) for g in c["stages"])
        zd = len(c.get("zdic_glyphs") or [])
        have = [g["stage_key"] for g in c["stages"] if g["glyph_images"]]
        gap = [g["stage_key"] for g in c["stages"] if not g["glyph_images"]]
        print("%-4s %-7d %-7d %-8d %s" % (c["char"], gi, zd, len(have), ",".join(gap) or "-"))

    if len(merged["chars"]) != TOTAL_N:
        sys.exit("合并后 %d 字，期望 %d 字" % (len(merged["chars"]), TOTAL_N))

    if args.dry_run:
        print("\n[dry-run] 未写文件。")
        return
    with open(CHAIN, "w", encoding="utf-8") as fh:
        json.dump(merged, fh, ensure_ascii=False, indent=2)
    print("\n[写出] %s（%.1f KB，%d 字）"
          % (CHAIN, os.path.getsize(CHAIN) / 1024.0, len(merged["chars"])))
    print("[提醒] 接着跑：python scripts/merge_zdic_into_chain.py && python scripts/split_chain.py")


if __name__ == "__main__":
    main()
