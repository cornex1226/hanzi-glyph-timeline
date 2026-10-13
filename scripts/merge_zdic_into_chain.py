# -*- coding: utf-8 -*-
"""把汉典 zdic 补充图（docs/data/zdic_glyphs.json）并入证据链总表。

做三件事：
  1. 给 docs/data/evidence_chain.json 的每个字填上 zdic_glyphs 与 zdic_coverage；
  2. 顶层补 zdic_source 的统计与 zdic_variant_map；
  3. 在 docs/证据链总表.md 末尾追加一节「补记：汉典 zdic 补充图源」。

必须用放宽权限运行（docs 对受限进程只读）。
"""

import glob
import json
import os
import collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAIN = os.path.join(ROOT, "docs", "data", "evidence_chain.json")
ZDIC = os.path.join(ROOT, "docs", "data", "zdic_glyphs.json")
TABLE = os.path.join(ROOT, "docs", "证据链总表.md")

# zdic 上的繁体/异体字头 -> 本表的简体字头
VARIANT_OF = {"學": "学", "從": "从", "雲": "云", "華": "花", "艸": "草",
             "風": "风", "馬": "马", "車": "车", "門": "门"}
# 字表顺序以 docs/data/evidence_chain.json 的 chars 为准（main() 里填入），
# 这样第二批 40 字接进来后无需再改本脚本。
BASES = []

STAGE_CN = {
    "oracle": "甲骨文", "bronze": "金文", "chuwenzi": "战国文字（楚）",
    "qinwenzi": "战国文字（秦）", "chuanchao": "传抄古文", "seal": "小篆",
    "shuowen": "说文篆", "clerical": "隶书", "kaishu": "楷书",
    "kangxi": "康熙字典体",
}
STAGE_ORDER = ["oracle", "bronze", "chuwenzi", "qinwenzi", "chuanchao", "seal",
               "shuowen", "clerical", "kaishu", "kangxi"]

CONFLICT_NOTE = [
    ("雷 × 金文",
     "汉典「雷」给出 5 张金文图，与 02-金文.md「雷：金文未见」直接矛盾。"
     "汉典图不附器名，无法据以坐实；但足以证明「金文完全没有『雷』」这一说法"
     "至少不是各库共识，网站上应写「各家口径不一」，不能写「金文无雷」。"),
    ("火 × 金文",
     "汉典「火」的金文字源栏为空（0 张），与 02-金文.md「火独体未见（仅作部件）」"
     "互相印证；但 Commons 仍有 4 张火-bronze* 摹写图，两条线并不一致。"),
    ("金 × 甲骨文",
     "汉典「金」无甲骨栏（0 张），印证 01-甲骨文.md「金最早见金文」。"),
    ("孝 × 甲骨文",
     "汉典「孝」无甲骨栏（0 张），印证 01-甲骨文.md「孝最早见金文」。"),
    ("草 / 艸 × 甲骨文、金文",
     "汉典「草」「艸」都没有甲骨栏与金文栏，印证「草（艸）甲骨金文均无」。"),
    ("花 × 上古各期",
     "汉典「花」只有说文篆 1、楷书 9、康熙字典体 1，甲骨/金文/楚/秦/传抄/小篆/隶书 全空，"
     "印证 03-战国文字与小篆.md「『花』在战国文字与《说文》中均无字」。"),
    ("云 / 雲 × 金文",
     "汉典「云」金文 1、「雲」金文 1，与 02-金文.md「雲 金文仅 1 例（姑發聑反劍 集成11718）且存疑」"
     "数量吻合，属互相印证的孤例。"),
]

HEADER = "\n\n---\n\n## 补记：汉典 zdic 补充图源\n"


def main():
    chain = json.load(open(CHAIN, encoding="utf-8"))
    zdic = json.load(open(ZDIC, encoding="utf-8"))
    recs = zdic["records"]
    BASES[:] = [c["char"] for c in chain["chars"]]
    print("[字表] %d 个字：%s" % (len(BASES), "".join(BASES)))

    # base -> [record]
    by_base = collections.defaultdict(list)
    for r in recs:
        base = VARIANT_OF.get(r["char"], r["char"])
        by_base[base].append(r)

    by_stage_files = collections.Counter()
    for r in recs:
        by_stage_files[r["stage_key"]] += 1

    for c in chain["chars"]:
        base = c["char"]
        own = by_base.get(base, [])
        c["zdic_glyphs"] = [
            {
                "char_variant": r["char"],
                "stage_key": r["stage_key"],
                "stage": r["stage"],
                "era": r["era"],
                "timeline_order": r["timeline_order"],
                "zdic_cat": r["zdic_cat"],
                "local_file": r["local_file"],
                "source_page": r["source_page"],
                "image_url": r["image_url"],
                "license_note": r["license_note"],
                "tracing_not_artifact": True,
                "has_catalogue_number": False,
            }
            for r in sorted(own, key=lambda x: (x["timeline_order"], x["char"], x["image_url"]))
        ]
        cov = collections.Counter(r["stage_key"] for r in own)
        c["zdic_coverage"] = {k: cov[k] for k in STAGE_ORDER if cov.get(k)}
        c["zdic_coverage_note"] = (
            "汉典补充图，全部为依字编重绘的摹写，图片本身不带片号/器名/简号；"
            "授权存疑，不得与 docs/glyphs/ 的公有领域图混列。")

    chain["zdic_source"].update({
        "record_count": len(recs),
        "file_count": len(glob.glob(os.path.join(ROOT, "docs", "glyphs_zdic", "*", "*"))),
        "local_dir": "docs/glyphs_zdic/<stage_key>/",
        "by_stage": {k: by_stage_files[k] for k in STAGE_ORDER if by_stage_files.get(k)},
        "by_char": {b: len(by_base.get(b, [])) for b in BASES},
        "variant_map": VARIANT_OF,
        "has_catalogue_number": False,
        "filled_negative_gaps": [
            "「雷」在 Commons 全部阶段 0 张图，汉典给出了甲骨/金文/隶书等各类字形。",
            "隶书在 Commons 图集里几乎只有「人」一个字有图，汉典补充了大量隶书字形。",
            "新增 Commons 完全没有的四类：战国文字（楚）、战国文字（秦）、传抄古文、说文篆。",
        ],
    })
    chain["zdic_conflicts"] = [{"topic": t, "note": n} for t, n in CONFLICT_NOTE]

    with open(CHAIN, "w", encoding="utf-8") as fh:
        json.dump(chain, fh, ensure_ascii=False, indent=2)
    print("[1/2] 已并入 evidence_chain.json：%d 条 zdic 记录 -> %d 个字" % (len(recs), len(chain["chars"])))

    # ---- 追加 markdown 补记 ----
    lines = [HEADER]
    lines.append("本节由 `scripts/merge_zdic_into_chain.py` 自动追加，记录第一图集（Wikimedia "
                 "Commons ACC，公有领域）之外的**补充图源**：汉典 zdic.net「字源字形」。\n")
    lines.append("> **授权提醒**：汉典 `/terms/` 自述 CC0 1.0，但这些字形图重摹自《甲骨文编》"
                 "《金文编》《说文解字》等**仍有版权**的现代字编，且其图片 CDN 对无 Referer 直连返回 "
                 "403。故本图源单列于 `docs/glyphs_zdic/`，**不得与公有领域的 `docs/glyphs/` 混为一谈**，"
                 "上站前须另行取得书面许可或替换。\n")
    lines.append("> **同样不是实物**：这些图与第一图集一样是依字编重绘的摹写，"
                 "**图片本身不带任何片号、器名、简号、碑名**，不能作为「哪片甲骨/哪件青铜器」的证据。\n")
    lines.append("### 一、为什么要补\n")
    lines.append("第一图集（Commons ACC）有两个硬缺口，前面各节的覆盖矩阵已经写明：\n")
    lines.append("1. **隶书**：Commons 图集里几乎只有「人」有图（`人-clerical.svg`、`人-hanjian.svg`）；\n"
                 "2. **「雷」**：Commons 全部阶段 0 张图。\n")
    lines.append("汉典每字都提供 7 类「字源字形」图，正好补上这两处，还额外带来 Commons 完全没有的四个阶段："
                 "**战国文字（楚）**、**战国文字（秦）**、**传抄古文**、**说文篆**（《说文》大徐/小徐篆体）。\n")
    lines.append("### 二、本次并入的数量\n")
    lines.append("采集字头 **%d** 个，共 **%d** 条记录、**%d** 个 SVG 文件。\n"
                 % (len(set(r["char"] for r in recs)), len(recs),
                    chain["zdic_source"]["file_count"]))
    lines.append("\n| 阶段键 | 中文 | 文件数 |\n|---|---|---|\n")
    for k in STAGE_ORDER:
        if by_stage_files.get(k):
            lines.append("| `%s` | %s | %d |\n" % (k, STAGE_CN[k], by_stage_files[k]))
    lines.append("\n逐字（含繁体/异体字头）文件数：%s。\n" % "、".join(
        "%s %d" % (b, len(by_base.get(b, []))) for b in BASES))
    lines.append("\n### 三、逐字 × 阶段覆盖（数字＝文件数，`.` ＝汉典也没有）\n")
    lines.append("\n| 字 | " + " | ".join(STAGE_CN[k] for k in STAGE_ORDER) + " |\n")
    lines.append("|---|" + "---|" * len(STAGE_ORDER) + "\n")
    for b in BASES:
        cnt = collections.Counter(r["stage_key"] for r in by_base.get(b, []))
        lines.append("| %s | " % b + " | ".join(
            str(cnt[k]) if cnt.get(k) else "." for k in STAGE_ORDER) + " |\n")
    lines.append("\n### 四、与文字报告的互证／矛盾\n")
    lines.append("\n下面的「空」既可能真的是没有，也可能只是汉典未收，必须与 01–05 号报告"
                 "「该库未收 ≠ 不存在」的口径一起读。\n")
    for t, n in CONFLICT_NOTE:
        lines.append("\n- **%s**：%s" % (t, n))
    lines.append("\n### 五、逐条记录位置\n")
    lines.append("\n- 机器可读清单：`docs/data/zdic_glyphs.json`（%d 条，含 `local_file`、"
                 "`source_page`、`image_url`、`license_note`）\n" % len(recs))
    lines.append("- 图片目录：`docs/glyphs_zdic/<stage_key>/<字>-<zdic类目>-<原文件名>.svg`\n")
    lines.append("- 证据链总表中每字的 `zdic_glyphs` 与 `zdic_coverage` 字段已一并填好"
                 "（`docs/data/evidence_chain.json`）。\n")
    lines.append("- 复现脚本：`scripts/collect_zdic_glyphs.py`（采集）＋ "
                 "`scripts/merge_zdic_into_chain.py`（并入）。\n")

    # 幂等：先删掉上一次由本脚本追加的那一节，再重写，避免重跑时越堆越多
    old = open(TABLE, encoding="utf-8").read() if os.path.exists(TABLE) else ""
    if HEADER in old:
        old = old[:old.index(HEADER)]
    with open(TABLE, "w", encoding="utf-8") as fh:
        fh.write(old + "".join(lines))
    print("[2/2] 已重写补记节到 证据链总表.md（幂等）")


if __name__ == "__main__":
    main()
