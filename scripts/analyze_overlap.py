# -*- coding: utf-8 -*-
"""统计各字·各期实物著录的重合度：到底重合在哪里、由什么造成。"""
import json, os, re, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAIN = os.path.join(ROOT, "docs", "data", "evidence_chain.json")
ART = os.path.join(ROOT, "docs", "data", "artifacts.json")

chain = json.load(open(CHAIN, encoding="utf-8"))
chars = chain["chars"]
art = json.load(open(ART, encoding="utf-8")) if os.path.exists(ART) else {"artifacts": []}

# ---------- 1. 逐期著录抽取 ----------
slots = []          # (char, stage_key, type, citation, certainty)
for c in chars:
    for st in c["stages"]:
        for ev in st.get("evidence", []):
            slots.append((c["char"], st["stage_key"], ev.get("type", ""), (ev.get("citation") or "").strip(), ev.get("certainty", "")))

print("== 总览 ==")
print("字 %d  期槽 %d  著录条目 %d" % (len(chars), len(chars) * 7, len(slots)))
print("按类型：", dict(collections.Counter(t for _, _, t, _, _ in slots).most_common()))

# ---------- 2. 抽取「实物标识」 ----------
def artifacts_of(typ, cit):
    """把一条著录压成一个或多个可比较的实物标识；返回 [] 表示不是实物级著录。"""
    if not cit or cit in ("无", "—"):
        return []
    out = []
    if typ == "甲骨片号":
        out += ["合集" + n for n in re.findall(r"《合集》\s*(\d+)", cit)]
        out += ["屯南" + n for n in re.findall(r"《屯南》\s*(\d+)", cit)]
        out += ["英" + n for n in re.findall(r"《英》\s*(\d+)", cit)]
    elif typ == "青铜器名+集成号":
        out += ["集成" + n for n in re.findall(r"集成\s*(\d+)", cit)]
        if not out:
            out += re.findall(r"([\u4e00-\u9fff]{2,5}(?:鼎|簋|盤|盘|卣|壺|壶|鐘|钟|節|节|尊|鬲|盨|盉|匜|豆|鑑|鉴|鐃|铙|戈|劍|剑))", cit)
    elif typ in ("碑名", "碑名+录文"):
        out += re.findall(r"《([^》]{2,12})》", cit)
    elif typ in ("簡號+篇名", "簡牍篇名+簡號", "簡帛批次"):
        out += re.findall(r"《([^》]{2,20})》", cit)
    elif typ in ("出土實物", "實物出處"):
        out += re.findall(r"《([^》]{2,12})》", cit)
        if not out:
            out.append(cit[:14])
    return out

buckets = collections.defaultdict(list)     # 标识 -> [(char, stage_key)]
for ch, sk, typ, cit, cert in slots:
    for a in artifacts_of(typ, cit):
        buckets[a].append((ch, sk))

print("\n== 实物级标识的出现次数（Top 25）==")
rows = sorted(buckets.items(), key=lambda kv: -len(kv[1]))
for a, lst in rows[:25]:
    cs = sorted(set(x[0] for x in lst))
    print("  %-18s %3d 次  覆盖 %2d 字  %s" % (a, len(lst), len(cs), "".join(cs)[:30]))
print("  实物级标识总数 %d，其中只出现在 1 个字上的 %d 个（%.0f%%）"
      % (len(rows), sum(1 for _, l in rows if len(set(x[0] for x in l)) == 1),
         100.0 * sum(1 for _, l in rows if len(set(x[0] for x in l)) == 1) / max(1, len(rows))))

# ---------- 3. 按期统计集中度 ----------
print("\n== 分期集中度（每期：槽数 / 互异著录 / 互异实物标识 / 最热一条占比）==")
by_stage = collections.defaultdict(lambda: {"slots": 0, "cits": set(), "arts": set(), "hot": collections.Counter()})
for ch, sk, typ, cit, cert in slots:
    d = by_stage[sk]
    d["slots"] += 1
    if cit:
        d["cits"].add(cit)
        d["hot"][cit] += 1
    for a in artifacts_of(typ, cit):
        d["arts"].add(a)
for sk in ["oracle", "bronze", "slip", "bigseal", "seal", "clerical", "kaishu"]:
    d = by_stage[sk]
    top = d["hot"].most_common(1)
    print("  %-9s 槽 %3d  互异著录 %3d  互异实物 %3d  最热 %s ×%d"
          % (sk, d["slots"], len(d["cits"]), len(d["arts"]),
             (top[0][0][:22] + "…") if top else "—", top[0][1] if top else 0))

# ---------- 4. 网站实测：实物照片能对上哪些字 ----------
print("\n== 实物照片（artifacts.json）实际匹配到哪些字·期 ==")
names = {a["id"]: (a.get("names") or []) for a in art.get("artifacts", [])}
hit = collections.defaultdict(set)
for c in chars:
    for st in c["stages"]:
        blob = " ".join((ev.get("citation") or "") for ev in st.get("evidence", []))
        for aid, nms in names.items():
            if any(n and n in blob for n in nms):
                hit[aid].add(c["char"])
cov = []
for aid, _ in names.items():
    cs = sorted(hit.get(aid, ()))
    if cs:
        cov.append((aid, cs))
cov.sort(key=lambda kv: -len(kv[1]))
for aid, cs in cov:
    print("  %-18s 命中 %2d 字  %s" % (aid, len(cs), "".join(cs)))
print("  19 件里有 %d 件命中；被覆盖率：%d/%d 字至少命中一件"
      % (len(cov), len(set().union(*[set(v) for _, v in cov]) if cov else set()), len(chars)))

# ---------- 5. 单字看重合 ----------
print("\n== 抽样：一个字七期的实物标识 ==")
for pick in ("木", "金", "学", "雷", "孝"):
    c = next(x for x in chars if x["char"] == pick)
    print("  【%s】" % pick)
    for st in c["stages"]:
        ids = []
        for ev in st.get("evidence", []):
            ids += artifacts_of(ev.get("type", ""), ev.get("citation", ""))
        if ids:
            print("     %-9s %s" % (st["stage_key"], " / ".join(ids[:6])))
