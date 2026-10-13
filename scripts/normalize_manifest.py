#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""规整 Commons 图片清单里「小写后同路径」的记录（NTFS 大小写不敏感导致）。

背景
  Wikimedia Commons 上 `人-mingti-Kangxi.svg` 与 `人-mingti-kangxi.svg` 是两个
  不同文件（哈希目录不同），但本机 NTFS 大小写不敏感，落盘时写进同一个路径，
  于是清单里出现两条记录指向同一个文件、而 `local_file` 字符串大小写不同。
  这会让「清单条数 vs 盘上文件数」对不上，也会让下游按字符串比较的检查误报。

本脚本做的事
  1. 按 `local_file` 的小写分组，把同组的记录统一到盘上**真实存在**的那个文件名；
  2. 给这些记录打 `is_duplicate_file: true` 与 `same_image_as`（互指）；
  3. 重建顶层 `file_audit` 统计（records / distinct_local_files / case_shared_files）。
  **必须在 scripts/assemble_extra40.py 之前跑**（清单是它的输入）。

用法
  python scripts/normalize_manifest.py          # 规整并写回
  python scripts/normalize_manifest.py --check  # 只报告
"""

import argparse
import collections
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "docs", "data", "commons_glyphs.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    m = json.load(open(MANIFEST, encoding="utf-8"))
    recs = m["records"]
    groups = collections.defaultdict(list)
    for r in recs:
        groups[(r.get("local_file") or "").replace("\\", "/").lower()].append(r)

    shared = {k: v for k, v in groups.items() if len(v) > 1}
    changed = 0
    for k, v in sorted(shared.items()):
        exists = [r["local_file"] for r in v if os.path.exists(os.path.join(ROOT, r["local_file"]))]
        real = exists[0] if exists else v[0]["local_file"]
        for i, r in enumerate(v):
            r["is_duplicate_file"] = True
            r["same_image_as"] = [x["commons_title"] for j, x in enumerate(v) if j != i]
            if r["local_file"] != real:
                r["local_file"] = real
                changed += 1

    distinct = {os.path.normcase(r["local_file"]) for r in recs}
    audit = {
        "records": len(recs),
        "distinct_local_files": len(distinct),
        "case_shared_files": [
            {"local_file": v[0]["local_file"],
             "commons_titles": [r["commons_title"] for r in v],
             "note": "Commons 上是不同文件，本机 NTFS 大小写不敏感，落成同一个文件"}
            for _k, v in sorted(shared.items())
        ],
        "note": "distinct_local_files 小于 records 是正常的：少数大小写撞名记录共用同一个位图。",
    }

    print("[清单] 记录 %d 条 / 互异路径 %d 个 / 大小写撞名组 %d 组（改写 %d 条）"
          % (len(recs), len(distinct), len(shared), changed))
    for g in audit["case_shared_files"]:
        print("   - %s  <-  %s" % (g["local_file"], " ＋ ".join(g["commons_titles"])))

    # 已废弃的中间产物
    legacy = [
        "docs/glyphs/oracle/云-oracle.svg",
        "docs/glyphs/seal/云-seal.svg",
    ]
    legacy = [x for x in legacy if os.path.exists(os.path.join(ROOT, x))]

    if args.check:
        print("[check] 未写文件。")
        return
    m["file_audit"] = audit
    m["legacy_vector_files_not_in_manifest"] = legacy
    with open(MANIFEST, "w", encoding="utf-8") as fh:
        json.dump(m, fh, ensure_ascii=False, indent=2)
    print("[写出] %s（%.1f KB）" % (MANIFEST, os.path.getsize(MANIFEST) / 1024.0))


if __name__ == "__main__":
    main()
