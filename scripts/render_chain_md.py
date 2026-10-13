#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""由 docs/data/evidence_chain.json 生成可读的 docs/证据链总表.md。

用法
  python scripts/render_chain_md.py            # 生成
  python scripts/render_chain_md.py --dry-run  # 只打印规模

保留规则
  文件末尾由 scripts/merge_zdic_into_chain.py 追加的「## 补记：汉典 zdic 补充图源」
  一节会被**原样保留**在末尾（本脚本只重写正文部分）。
  因此推荐顺序：merge_zdic_into_chain.py -> render_chain_md.py -> split_chain.py。
"""

import argparse
import collections
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "docs", "data")
CHAIN = os.path.join(DATA, "evidence_chain.json")
OUT = os.path.join(ROOT, "docs", "证据链总表.md")
TAIL_MARK = "## 补记：汉典 zdic 补充图源"

GROUPS = [
    ("oracle",   ["oracle"],                  "甲骨文",   "商代·甲骨刻辞"),
    ("bronze",   ["bronze"],                  "金文",     "商周·青铜器铭文"),
    ("slip",     ["slip", "silk"],            "战国文字", "战国秦汉简牍／帛书"),
    ("bigseal",  ["bigseal"],                 "大篆",     "籀文／大篆"),
    ("seal",     ["seal"],                    "小篆",     "《说文解字》小篆"),
    ("clerical", ["clerical", "hanjian"],     "隶书",     "秦汉隶书／汉简"),
    ("kaishu",   ["kaishu", "kai", "mingti"], "楷书",     "魏晋以后楷书"),
]
RANK = {"确证": 0, "存疑": 1, "空白": 2}


def cell(c, gid):
    for s in c["stages"]:
        if s["stage_key"] == gid:
            ncm = len(s.get("glyph_images") or [])
            return s, ncm, len(c.get("zdic_glyphs") or []) and sum(
                1 for z in c["zdic_glyphs"] if z["stage_key"] in dict(
                    (g[0], g[1]) for g in GROUPS)[gid]
                + (["silk"] if gid == "slip" else []) + (["hanjian"] if gid == "clerical" else [])
                + (["kai", "mingti"] if gid == "kaishu" else []))
    return None, 0, 0


def zdic_count(c, gid):
    keys = set(dict((g[0], g[1]) for g in GROUPS)[gid])
    if gid == "slip":
        keys.add("silk")
    if gid == "clerical":
        keys.add("hanjian")
    if gid == "kaishu":
        keys |= {"kai", "mingti"}
    return sum(1 for z in c.get("zdic_glyphs") or [] if z.get("stage_key") in keys)


def cert_of(stage):
    cs = [e.get("certainty") for e in (stage.get("evidence") or [])]
    cs = [x for x in cs if x in RANK]
    return min(cs, key=lambda x: RANK[x]) if cs else "空白"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    chain = json.load(open(CHAIN, encoding="utf-8"))
    chars = chain["chars"]
    cm = json.load(open(os.path.join(DATA, "commons_glyphs.json"), encoding="utf-8"))
    zd = json.load(open(os.path.join(DATA, "zdic_glyphs.json"), encoding="utf-8"))

    tail = ""
    if os.path.exists(OUT):
        old = open(OUT, encoding="utf-8").read()
        if TAIL_MARK in old:
            tail = old[old.index(TAIL_MARK) - 8 if old[old.index(TAIL_MARK) - 8:old.index(TAIL_MARK)].strip() == "---" else old.index(TAIL_MARK):]
            tail = old[old.index(TAIL_MARK):]
            # 把分隔线也带回来
            cut = old.rindex("---", 0, old.index(TAIL_MARK))
            tail = "---\n\n" + old[old.index(TAIL_MARK):]

    L = []
    toc = collections.Counter()
    L.append("# 汉字字形证据链总表\n\n")
    L.append("> 本文件由 `scripts/render_chain_md.py` 从 `docs/data/evidence_chain.json` 自动生成，"
             "**请勿手改**。\n> 要改内容请改数据或各份调研报告，然后重跑脚本；文件末尾的「补记」一节"
             "由 `scripts/merge_zdic_into_chain.py` 负责。\n\n")
    ncm = sum(len(s.get("glyph_images") or []) for c in chars for s in c["stages"])
    nzd = sum(len(c.get("zdic_glyphs") or []) for c in chars)
    L.append("**规模**：%d 个字；第一图集（Commons ACC）**%d** 张、补充图集（汉典 zdic）**%d** 张，"
             "合计 **%d** 张摹写字形。\n\n" % (len(chars), ncm, nzd, ncm + nzd))

    L.append("## 一、怎么读这张表\n\n")
    L.append("每一期的「核对状态」只有三档，定义与数据文件里的 `certainty_levels` 完全一致：\n\n")
    for k in ("确证", "存疑", "空白"):
        v = (chain.get("certainty_levels") or {}).get(k)
        L.append("- **【%s】** %s\n" % (k, v or ""))
    L.append("\n另外：**✗ 缺环** ＝ 该期在 Commons 与汉典两个图集里都没有任何字形实例"
             "（不是「没查到」，是「确实没有」或「本次两库都无」）。\n\n")

    L.append("## 二、两个图集\n\n")
    L.append("| 目录 | 张数 | 互异内容 | 授权 | 能不能当实物证据 |\n|---|---|---|---|---|\n")
    gs = (chain.get("glyph_source") or {}).get("counts") or {}
    L.append("| `docs/glyphs/` | %d | %s | **Public domain**（Wikimedia Commons ACC 系列） "
             "| ❌ 是依《說文解字》《六書通》《金文编》《續甲骨文编》重绘的**摹写**，图片本身不带片号／器名 |\n"
             % (len(cm["records"]), gs.get("distinct_bitmap_files", "—")))
    L.append("| `docs/glyphs_zdic/` | %d | %d | **存疑**（zdic `/terms/` 自述 CC0，但字形图重摹自仍有版权的现代字编） "
             "| ❌ 同样是摹写，**不带片号／器名／简号**（`has_catalogue_number: false`） |\n\n"
             % (len(zd["records"]), (chain.get("zdic_source") or {}).get("record_count") and
                (chain.get("zdic_source") or {}).get("record_count") or len(zd["records"])))
    L.append("> **实物出处只在「期」这一级**：下面的出处（片号、器名＋集成号、简牍篇名＋简号、碑名、"
             "《说文》卷次页码）是该**阶段**的代表著录，**不是某一张图专属**。表里每条末尾的"
             "「来源」指向 `docs/provenance/` 里的调研报告。\n\n")

    L.append("## 三、覆盖总览\n\n")
    L.append("格内 `Commons数/汉典数`，后面的字是该期核对状态；`✗` ＝缺环。\n\n")
    L.append("| 字 | " + " | ".join(g[2] for g in GROUPS) + " | 合计 |\n")
    L.append("|---|" + "---|" * (len(GROUPS) + 1) + "\n")
    for c in chars:
        row, tot = [], 0
        for gid, keys, name, era in GROUPS:
            s = [x for x in c["stages"] if x["stage_key"] == gid][0]
            a, b = len(s.get("glyph_images") or []), zdic_count(c, gid)
            tot += a + b
            if a + b == 0:
                row.append("✗")
            else:
                row.append("%d/%d %s" % (a, b, cert_of(s)))
                toc[cert_of(s)] += 1
        L.append("| **%s** | %s | %d |\n" % (c["char"], " | ".join(row), tot))

    L.append("\n## 四、逐字证据\n\n")
    for c in chars:
        ch = c["char"]
        a = sum(len(s.get("glyph_images") or []) for s in c["stages"])
        b = len(c.get("zdic_glyphs") or [])
        L.append("### %s\n\n" % ch)
        var = [v for v in (c.get("variants") or []) if v != ch]
        L.append("字形合计 **%d** 张（Commons %d ＋ 汉典 %d）。%s\n\n"
                 % (a + b, a, b, ("异体／繁体字头：%s。" % "、".join(var)) if var else ""))
        for gid, keys, name, era in GROUPS:
            s = [x for x in c["stages"] if x["stage_key"] == gid][0]
            gi, nz = s.get("glyph_images") or [], zdic_count(c, gid)
            if gi or nz:
                L.append("#### %s · %s（Commons %d / 汉典 %d）\n\n" % (name, era, len(gi), nz))
            else:
                L.append("#### %s · %s —— ✗ 缺环\n\n" % (name, era))
            for e in s.get("evidence") or []:
                if e.get("citation") == "无" and e.get("certainty") == "空白":
                    continue
                L.append("- **【%s】%s**：%s　*来源：%s*\n"
                         % (e.get("certainty"), e.get("type"), e.get("citation"), e.get("source")))
            if s.get("note"):
                L.append("- 说明：%s\n" % s["note"].replace("\n", " "))
            files = [im.get("local_file") for im in gi]
            zfiles = [z.get("local_file") for z in (c.get("zdic_glyphs") or [])
                      if z.get("stage_key") in set(keys) | ({"silk"} if gid == "slip" else set())
                      | ({"hanjian"} if gid == "clerical" else set())
                      | ({"kai", "mingti"} if gid == "kaishu" else set())]
            if files or zfiles:
                shown = (files + zfiles)[:10]
                L.append("- 图片：%s%s\n" % ("、".join("`%s`" % f for f in shown),
                                            ("，等 %d 张" % (len(files) + len(zfiles))) if len(files) + len(zfiles) > 10 else ""))
            L.append("\n")

    L.append("## 五、口径矛盾与存疑\n\n")
    kc = chain.get("known_conflicts") or []
    zc = chain.get("zdic_conflicts") or []
    L.append("- `known_conflicts`：%d 条；`zdic_conflicts`：%d 条。\n\n" % (len(kc), len(zc)))
    for x in kc:
        if isinstance(x, dict):
            L.append("- **%s**：%s　*（%s）*\n" % (x.get("topic"), x.get("detail"),
                                                 "、".join(x.get("sources") or []) if isinstance(x.get("sources"), list) else x.get("sources")))
    for x in zc:
        if isinstance(x, dict):
            L.append("- **%s**：%s\n" % (x.get("topic"), x.get("note")))

    L.append("\n## 六、未能核实的清单\n\n")
    us = chain.get("unverified_summary_sources") or {}
    if isinstance(us, dict):
        for k in sorted(us):
            v = us[k]
            if isinstance(v, list):
                L.append("- **%s**（%d 条）：%s\n\n" % (k, len(v), "；".join(str(i) for i in v[:12])))
            else:
                L.append("- **%s**：%s\n" % (k, v))
    else:
        L.append("- %s\n" % us)

    body = "".join(L)
    if tail:
        body += "\n---\n\n" + tail
    if args.dry_run:
        print("[dry-run] 正文 %d 字符、%d 行；补记保留 %s"
              % (len(body), body.count("\n"), "是" if tail else "否"))
        return
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(body)
    print("[写出] %s（%.1f KB，%d 行）；补记保留：%s"
          % (OUT, os.path.getsize(OUT) / 1024.0, body.count("\n"), "是" if tail else "否"))


if __name__ == "__main__":
    main()
