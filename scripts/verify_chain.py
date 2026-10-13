#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""一手校验证据链（数据 / 图片 / 分片 / 网站装配口径），一次跑完所有检查。

用法
  python scripts/verify_chain.py            # 全量校验，打印逐字表
  python scripts/verify_chain.py --quiet    # 只打印问题与结论
  python scripts/verify_chain.py --expect 53

检查项
  A. evidence_chain.json：字表数量、每字 7 期齐全且 stage_keys 与网站 GROUPS 一致
  B. 每个 glyph_images / zdic_glyphs 的 local_file 都在盘上
  C. evidence 的 certainty 合法、citation 与 source 非空
  D. 缺环期（该期无任何图）必须有 note
  E. 图片清单与 chain 的引用数量一致；盘上没有未被引用的孤儿图片
  F. docs/data/chain/index.json 与每个分片存在、可解析、字数与图数与 chain 一致
"""

import argparse
import collections
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "docs", "data")
CHAIN = os.path.join(DATA, "evidence_chain.json")
COMMONS = os.path.join(DATA, "commons_glyphs.json")
ZDIC = os.path.join(DATA, "zdic_glyphs.json")
INDEX = os.path.join(DATA, "chain", "index.json")
GLYPHS = os.path.join(ROOT, "docs", "glyphs")
GLYPHS_ZDIC = os.path.join(ROOT, "docs", "glyphs_zdic")

# 必须与 assets/app.js 的 GROUPS 一致
GROUPS = [
    ("oracle",   ["oracle"]),
    ("bronze",   ["bronze"]),
    ("slip",     ["slip", "silk"]),
    ("bigseal",  ["bigseal"]),
    ("seal",     ["seal"]),
    ("clerical", ["clerical", "hanjian"]),
    ("kaishu",   ["kaishu", "kai", "mingti"]),
]
GIDS = [g[0] for g in GROUPS]
KEYMAP = dict(GROUPS)
CERTAINTIES = ("确证", "存疑", "空白")

# 汉典记录的 stage_key → 数据侧 7 主期的 stage_key（口径与 assets/app.js 的 GROUPS keys 相同）
ZDIC_KEY_TO_GID = {
    "oracle": "oracle", "bronze": "bronze",
    "chuwenzi": "slip", "qinwenzi": "slip",
    "chuanchao": "bigseal",
    "seal": "seal", "shuowen": "seal",
    "clerical": "clerical",
    "kaishu": "kaishu", "kangxi": "kaishu",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--expect", type=int, default=None, help="期望的字数（默认不检查）")
    args = ap.parse_args()

    P = []
    def bad(msg):
        P.append(msg)

    chain = json.load(open(CHAIN, encoding="utf-8"))
    chars = chain["chars"]
    cm_recs = json.load(open(COMMONS, encoding="utf-8"))["records"]
    zd_recs = json.load(open(ZDIC, encoding="utf-8"))["records"] if os.path.exists(ZDIC) else []

    if args.expect is not None and len(chars) != args.expect:
        bad("字表 %d 个，期望 %d 个" % (len(chars), args.expect))
    if len({c["char"] for c in chars}) != len(chars):
        bad("字表里有重字")

    # ---------- A/B/C/D ----------
    cm_ref, zd_ref = set(), set()
    gaps = []
    rows = []
    for c in chars:
        ch = c["char"]
        st = c.get("stages") or []
        if [s.get("stage_key") for s in st] != GIDS:
            bad("%s：stages 的 stage_key 顺序/集合不是 7 主期（%s）"
                % (ch, ",".join(str(s.get("stage_key")) for s in st)))
        ncm, nzd, ngap = 0, 0, []
        # 缺环口径＝该期「Commons 图 + 汉典图」都为 0（与 assets/app.js buildModel 一致）
        nzd_by_gid = collections.Counter()
        for z in c.get("zdic_glyphs") or []:
            g = ZDIC_KEY_TO_GID.get(z.get("stage_key"))
            if g:
                nzd_by_gid[g] += 1
        for s in st:
            gid = s.get("stage_key")
            if list(s.get("stage_keys") or []) != KEYMAP.get(gid):
                bad("%s/%s：stage_keys 与 GROUPS 不一致（%s）" % (ch, gid, s.get("stage_keys")))
            gi = s.get("glyph_images") or []
            ncm += len(gi)
            for im in gi:
                lf = im.get("local_file")
                if not lf:
                    bad("%s/%s：有条 glyph_image 没有 local_file" % (ch, gid))
                    continue
                if not os.path.exists(os.path.join(ROOT, lf)):
                    bad("%s/%s：图片不在盘上 %s" % (ch, gid, lf))
                ok = gid in KEYMAP and any(lf.replace("\\", "/").startswith("docs/glyphs/%s/" % k)
                                           for k in KEYMAP[gid])
                if not ok:
                    bad("%s/%s：图片路径的子期不在本期 stage_keys 内 %s" % (ch, gid, lf))
                cm_ref.add(lf.replace("\\", "/"))
            ev = s.get("evidence") or []
            if not ev:
                bad("%s/%s：evidence 为空（应至少有一条空白占位）" % (ch, gid))
            for e in ev:
                if e.get("certainty") not in CERTAINTIES:
                    bad("%s/%s：certainty 非法 %r" % (ch, gid, e.get("certainty")))
                if not (e.get("citation") or "").strip():
                    bad("%s/%s：evidence 缺 citation" % (ch, gid))
                if not (e.get("source") or "").strip():
                    bad("%s/%s：evidence 缺 source" % (ch, gid))
            if not gi and not nzd_by_gid.get(gid):
                ngap.append(gid)
                if not (s.get("note") or "").strip():
                    bad("%s/%s：缺环期没有 note" % (ch, gid))
        for z in c.get("zdic_glyphs") or []:
            lf = (z.get("local_file") or "").replace("\\", "/")
            nzd += 1
            if not lf or not os.path.exists(os.path.join(ROOT, lf)):
                bad("%s：汉典图片不在盘上 %s" % (ch, lf))
            zd_ref.add(lf)
        n_have = len([s for s in st
                      if (s.get("glyph_images") or []) or nzd_by_gid.get(s.get("stage_key"))])
        rows.append((ch, ncm, nzd, n_have, ngap))

    # ---------- E ----------
    # 注意：NTFS 大小写不敏感，清单里可能存在「同名不同大小写」的两条记录指向同一个文件，
    # 所以这里一律按小写比较集合，不能直接比条数。
    cm_files = {(r.get("local_file") or "").replace("\\", "/").lower() for r in cm_recs}
    ref_files = {lf.lower() for lf in cm_ref}
    if cm_files - ref_files:
        bad("Commons 清单里有 %d 个文件没有被任何字引用（前几个：%s）"
            % (len(cm_files - ref_files), ", ".join(sorted(cm_files - ref_files)[:3])))
    if ref_files - cm_files:
        bad("chain 引用了 %d 个不在 Commons 清单里的文件（前几个：%s）"
            % (len(ref_files - cm_files), ", ".join(sorted(ref_files - cm_files)[:3])))
    for r in cm_recs:
        lf = (r.get("local_file") or "").replace("\\", "/")
        if not os.path.exists(os.path.join(ROOT, lf)):
            bad("Commons 清单里的图片不在盘上 %s" % lf)
    for r in zd_recs:
        lf = (r.get("local_file") or "").replace("\\", "/")
        if not os.path.exists(os.path.join(ROOT, lf)):
            bad("汉典清单里的图片不在盘上 %s" % lf)
    if zd_recs:
        zd_files = {(r.get("local_file") or "").replace("\\", "/").lower() for r in zd_recs}
        if zd_files - {lf.lower() for lf in zd_ref}:
            bad("汉典清单里有 %d 个文件没有被任何字引用" % len(zd_files - {lf.lower() for lf in zd_ref}))
        if {lf.lower() for lf in zd_ref} - zd_files:
            bad("chain 引用了 %d 个不在汉典清单里的文件" % len({lf.lower() for lf in zd_ref} - zd_files))

    def rel(p):
        return os.path.relpath(p, ROOT).replace("\\", "/")

    on_disk = {rel(p) for p in glob.glob(os.path.join(GLYPHS, "**", "*.png"), recursive=True)
               + glob.glob(os.path.join(GLYPHS, "**", "*.svg"), recursive=True)}
    legacy = {(x or "").replace("\\", "/") for x in (chain.get("legacy_svg_files") or [])}
    known = {x.lower() for x in cm_ref} | {x.lower() for x in legacy}
    unexpected_orphans = sorted(p for p in on_disk if p.lower() not in known)
    if unexpected_orphans:
        bad("docs/glyphs/ 里有 %d 个未被引用的文件（前几个：%s）"
            % (len(unexpected_orphans), ", ".join(unexpected_orphans[:3])))
    legacy_missing = [x for x in legacy if x.lower() not in {p.lower() for p in on_disk}]
    if legacy_missing:
        bad("chain.legacy_svg_files 里列了盘上不存在的文件：%s" % ", ".join(sorted(legacy_missing)))

    # ---------- F ----------
    if not os.path.exists(INDEX):
        bad("缺 docs/data/chain/index.json（先跑 scripts/split_chain.py）")
    else:
        idx = json.load(open(INDEX, encoding="utf-8"))
        ichars = [c["char"] for c in (idx.get("chars") or [])]
        if ichars != [c["char"] for c in chars]:
            bad("index.json 的字表与 evidence_chain.json 不一致")
        by = {c["char"]: c for c in chars}
        for ic in idx.get("chars") or []:
            ch = ic["char"]
            c = by.get(ch)
            if not c:
                bad("index.json 里的 %s 不在 chain 里" % ch)
                continue
            ncm = sum(len(s.get("glyph_images") or []) for s in c["stages"])
            nzd = len(c.get("zdic_glyphs") or [])
            if ic.get("commons") != ncm or ic.get("zdic") != nzd or ic.get("total") != ncm + nzd:
                bad("index.json 的 %s 计数不符：索引 %s/%s/%s，chain %d/%d/%d"
                    % (ch, ic.get("commons"), ic.get("zdic"), ic.get("total"), ncm, nzd, ncm + nzd))
            fp = os.path.join(DATA, "chain", ch + ".json")
            if not os.path.exists(fp):
                bad("缺分片 %s" % fp)
            else:
                frag = json.load(open(fp, encoding="utf-8"))
                fc = (frag.get("chars") or [{}])[0]
                if [s.get("stage_key") for s in fc.get("stages") or []] != GIDS:
                    bad("分片 %s.json 的 stages 不是 7 主期" % ch)
                if fc.get("char") != ch:
                    bad("分片 %s.json 的字不对（%s）" % (ch, fc.get("char")))
        missing = [c["char"] for c in chars if not os.path.exists(os.path.join(DATA, "chain", c["char"] + ".json"))]
        if missing:
            bad("缺 %d 个分片：%s" % (len(missing), "".join(missing)))

    # ---------- 报表 ----------
    if not args.quiet:
        print("%-4s %-8s %-7s %-7s %-8s %s" % ("字", "Commons", "汉典", "合计", "有图期", "缺环期"))
        for ch, ncm, nzd, nhave, ngap in rows:
            print("%-4s %-8d %-7d %-7d %-8d %s" % (ch, ncm, nzd, ncm + nzd, nhave,
                                                   ",".join(ngap) or "-"))
    tot_cm = sum(r[1] for r in rows)
    tot_zd = sum(r[2] for r in rows)
    print("\n[汇总] %d 字；Commons %d 张、汉典 %d 张、合计 %d 张；缺环格 %d 个"
          % (len(chars), tot_cm, tot_zd, tot_cm + tot_zd, sum(len(r[4]) for r in rows)))
    print("[汇总] chain 文件 %.1f KB；index.json %s"
          % (os.path.getsize(CHAIN) / 1024.0,
             ("%.1f KB" % (os.path.getsize(INDEX) / 1024.0)) if os.path.exists(INDEX) else "缺失"))

    if P:
        print("\n[问题] %d 条：" % len(P))
        for p in P[:80]:
            print("   -", p)
        sys.exit(1)
    print("\n[通过] 全部检查通过。")


if __name__ == "__main__":
    main()
