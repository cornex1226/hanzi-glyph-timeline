#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把「结构化证据（结构整理子代理产出）」＋「Commons 图片清单」装配成第二批 40 字的证据链。

输入
  docs/data/commons_glyphs.json        图片清单（collect_commons_glyphs.py 生成）
  research/chain_new40_part*.json      结构化证据（见 research/brief_structurer.md）
输出
  docs/data/evidence_chain_extra40.json   40 字，字段与 docs/data/evidence_chain.json 完全同构

用法
  python scripts/assemble_extra40.py            # 校验 + 写出
  python scripts/assemble_extra40.py --check    # 只校验，不写文件

装配规则
  · 7 主期的元数据（stage/stage_keys/era/timeline_order）由本脚本按固定表填，子代理不必写。
  · glyph_images 由本脚本从 commons_glyphs.json 按 (字, stage_key) 取，子代理不得写。
  · zdic_glyphs 留空，由 scripts/merge_zdic_into_chain.py 之后统一填。
  · 子代理只提供每期的 evidence（可空）与 note。
  · 某期 evidence 为空时，按 certainty_levels 的定义补一条「空白」占位。
"""

import argparse
import collections
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
DATA = os.path.join(DOCS, "data")
RESEARCH = os.path.join(ROOT, "research")
CHAIN = os.path.join(DATA, "evidence_chain.json")
COMMONS = os.path.join(DATA, "commons_glyphs.json")
OUT = os.path.join(DATA, "evidence_chain_extra40.json")

# 7 主期 → 数据里的阶段键（必须与 assets/app.js 的 GROUPS 一致）
GROUPS = [
    ("oracle",   ["oracle"],                  "甲骨文",   "商代·甲骨刻辞",      10),
    ("bronze",   ["bronze"],                  "金文",     "商周·青铜器铭文",    20),
    ("slip",     ["slip", "silk"],            "战国文字", "战国秦汉简牍／帛书",  30),
    ("bigseal",  ["bigseal"],                 "大篆",     "籀文／大篆",         40),
    ("seal",     ["seal"],                    "小篆",     "《说文解字》小篆",    50),
    ("clerical", ["clerical", "hanjian"],     "隶书",     "秦汉隶书／汉简",      60),
    ("kaishu",   ["kaishu", "kai", "mingti"], "楷书",     "魏晋以后楷书",        70),
]
GROUP_IDS = [g[0] for g in GROUPS]
KNOWN_KEYS = set()
for _gid, _keys, _n, _e, _o in GROUPS:
    KNOWN_KEYS |= set(_keys)

GI_KEYS = ("local_file", "commons_title", "license", "is_tracing_not_artifact")
CERTAINTIES = ("确证", "存疑", "空白")

# 第二批 40 字（网站展示顺序）
NEW40 = list("日月风雨山川石田邑目耳口手心牛马羊犬虎舟车门刀弓鼎禾米桑林一三四五十大女子父母家")
assert len(NEW40) == 40, len(NEW40)


def blank_evidence():
    return [{"type": "实物出处", "citation": "无",
             "source": "commons_glyphs.json", "certainty": "空白"}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只校验，不写文件")
    args = ap.parse_args()

    commons = json.load(open(COMMONS, encoding="utf-8"))
    imgs = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in commons["records"]:
        imgs[r["char"]][r["stage_key"]].append({k: r.get(k) for k in GI_KEYS})

    parts = sorted(glob.glob(os.path.join(RESEARCH, "chain_new40_part*.json")))
    if not parts:
        sys.exit("找不到 research/chain_new40_part*.json —— 结构化证据还没产出")
    structured, conflicts, src_names = {}, [], []
    for p in parts:
        obj = json.load(open(p, encoding="utf-8"))
        src_names.append(os.path.relpath(p, ROOT).replace("\\", "/"))
        for c in obj.get("chars") or []:
            structured[c["char"]] = c
        conflicts.extend(obj.get("known_conflicts") or [])
    print("[输入] 结构化证据 %d 个文件、%d 个字；争议 %d 条"
          % (len(parts), len(structured), len(conflicts)))

    problems = []
    for ch in NEW40:
        if ch not in structured:
            problems.append("缺少结构化证据：%s" % ch)
    extra_chars = [c for c in structured if c not in NEW40]
    if extra_chars:
        problems.append("结构化证据里有不属于本批的字：%s" % "".join(extra_chars))
    for ch, bykey in imgs.items():
        for k in bykey:
            if ch in NEW40 and k not in KNOWN_KEYS:
                problems.append("图片阶段键落在 7 主期之外：%s / %s" % (ch, k))

    meta = json.load(open(CHAIN, encoding="utf-8"))
    meta = {k: v for k, v in meta.items() if k not in ("chars", "known_conflicts", "zdic_conflicts")}

    out_chars = []
    for ch in NEW40:
        s = structured.get(ch)
        if not s:
            continue
        st = s.get("stages") or {}
        stages = []
        for gid, keys, name, era, order in GROUPS:
            gi = []
            for k in keys:
                gi.extend(imgs[ch].get(k, []))
            cell = st.get(gid) or {}
            ev = cell.get("evidence") or []
            note = (cell.get("note") or "").strip()
            for e in ev:
                if e.get("certainty") not in CERTAINTIES:
                    problems.append("%s/%s 的 certainty 非法：%r" % (ch, gid, e.get("certainty")))
                if not (e.get("citation") or "").strip():
                    problems.append("%s/%s 有一条 evidence 没有 citation" % (ch, gid))
                if not (e.get("source") or "").strip():
                    problems.append("%s/%s 有一条 evidence 没有 source" % (ch, gid))
            if not ev:
                ev = blank_evidence()
            if not note:
                note = "该期在 Commons 与汉典均无字形实例。" if not gi else "本次未查到该期的实物著录。"
            stages.append({
                "stage_key": gid, "stage_keys": keys, "stage": name, "era": era,
                "timeline_order": order, "glyph_images": gi, "evidence": ev, "note": note,
            })
            for im in gi:
                fp = os.path.join(ROOT, im["local_file"] or "")
                if not im["local_file"] or not os.path.exists(fp):
                    problems.append("图片不存在：%s / %s" % (ch, im["local_file"]))
        out_chars.append({
            "char": ch,
            "variants": s.get("variants") or [ch],
            "zdic_glyphs": [],
            "stages": stages,
            "zdic_coverage": None,
            "zdic_coverage_note": "",
        })

        n = sum(len(g["glyph_images"]) for g in stages)
        have = [g["stage_key"] for g in stages if g["glyph_images"]]
        gap = [g["stage_key"] for g in stages if not g["glyph_images"]]
        certs = collections.Counter(e["certainty"] for g in stages for e in g["evidence"])
        print("  %s  图 %2d  有图期 %d ｜缺环 %-28s ｜确证%d/存疑%d/空白%d"
              % (ch, n, len(have), ",".join(gap) or "-",
                 certs["确证"], certs["存疑"], certs["空白"]))

    total_imgs = sum(len(g["glyph_images"]) for c in out_chars for g in c["stages"])
    print("[统计] %d 字 / %d 张 Commons 图" % (len(out_chars), total_imgs))
    if problems:
        print("\n[问题] %d 条：" % len(problems))
        for p in problems[:60]:
            print("   -", p)
        if not args.check:
            sys.exit("装配失败，未写文件。先修掉上面的问题。")
    else:
        print("[校验] 通过：7 期齐全、图片全部在盘上、certainty 与 citation/source 合法")

    if args.check:
        return
    extra = dict(meta)
    extra["generated_by"] = "第二批 40 字装配（scripts/assemble_extra40.py）"
    extra["generated_from"] = list(dict.fromkeys((meta.get("generated_from") or []) + src_names))
    extra["known_conflicts"] = conflicts
    extra["zdic_conflicts"] = []
    extra["chars"] = out_chars
    os.makedirs(DATA, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(extra, fh, ensure_ascii=False, indent=2)
    print("[写出] %s（%.1f KB）" % (OUT, os.path.getsize(OUT) / 1024.0))


if __name__ == "__main__":
    main()
