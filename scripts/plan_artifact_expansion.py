# -*- coding: utf-8 -*-
"""从 53 字的著录里反推「值得配实物图的器物/碑刻」清单，按能解锁的「字·期」数排序。

思路：现在照片只有 19 件，是瓶颈。与其拍脑袋列名器，不如直接看数据里
被引用了哪些实物、各自能覆盖多少个「字·期」槽位，优先采那些解锁最多的。

用法：
  python scripts/plan_artifact_expansion.py            # 打印排序清单
  python scripts/plan_artifact_expansion.py --json p   # 另存 JSON
"""
import json
import os
import re
import sys
import collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAIN = os.path.join(ROOT, "docs", "data", "evidence_chain.json")

VESSEL = r"鼎|簋|盤|盘|卣|壺|壶|鐘|钟|節|节|尊|鬲|盨|盉|匜|豆|鑑|鉴|鐃|铙|戈|劍|剑|簠|觥|觶|觚|爵|斝|缶|爐|炉|盂|殷|彝|匏|梪|盂"
# 「器名 （集成）N」或「器名 NNNN」
RE_PAIR = re.compile(r"([\u4e00-\u9fff]{1,7}(?:%s))[^；;。\n]{0,6}?集成\s*(\d{3,5})" % VESSEL)
RE_INT = re.compile(r"集成\s*(\d{3,5})")
RE_STELE = re.compile(r"《([^》]{2,14}?(?:碑|石經|石经|表|頌|颂|銘|铭|帖|志|誌))》")
SKIP = re.compile(r"^(合集|屯南|英|甲骨|簡|简|說文|说文)")


def main():
    chain = json.load(open(CHAIN, encoding="utf-8"))
    slot_of = collections.defaultdict(set)      # 名称 -> {(char, stage)}
    integ_of = {}                               # 名称 -> 集成号
    for c in chain["chars"]:
        for st in c["stages"]:
            for ev in st.get("evidence", []):
                cit = (ev.get("citation") or "")
                if not cit or cit == "无":
                    continue
                typ = ev.get("type", "")
                pairs = RE_PAIR.findall(cit)
                for nm, no in pairs:
                    nm = nm.strip()
                    slot_of[nm].add((c["char"], st["stage_key"]))
                    integ_of.setdefault(nm, no)
                if typ in ("碑名", "碑名+录文", "碑名+集成号"):
                    for nm in RE_STELE.findall(cit):
                        if SKIP.search(nm):
                            continue
                        slot_of[nm].add((c["char"], st["stage_key"]))
                # 青铜器类但没写集成号：抓「X鼎」这类
                if typ == "青铜器名+集成号" and not pairs:
                    for nm in re.findall(r"([\u4e00-\u9fff]{2,6}(?:%s))" % VESSEL, cit):
                        slot_of[nm].add((c["char"], st["stage_key"]))
    items = []
    for nm, slots in slot_of.items():
        items.append({"name": nm, "integrated_no": integ_of.get(nm, ""),
                      "chars": sorted({s[0] for s in slots}),
                      "stages": sorted({s[1] for s in slots}),
                      "slots": len(slots)})
    items.sort(key=lambda x: (-len(x["chars"]), -x["slots"], x["name"]))
    print("被引用的实物共 %d 个；按覆盖字数排序（前 60）：\n" % len(items))
    print("%-22s %-7s %4s %4s  %s" % ("名称", "集成", "字数", "槽位", "覆盖的字"))
    for it in items[:60]:
        print("%-22s %-7s %4d %4d  %s"
              % (it["name"], it["integrated_no"], len(it["chars"]), it["slots"], "".join(it["chars"])[:36]))
    cov = sum(len(it["chars"]) for it in items[:40])
    print("\n前 40 个实物的『字×件』覆盖量合计 %d（单字可被多件覆盖）" % cov)
    if "--json" in sys.argv:
        out = sys.argv[sys.argv.index("--json") + 1]
        json.dump({"generated_by": "scripts/plan_artifact_expansion.py", "items": items},
                  open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("已写出", out)


if __name__ == "__main__":
    main()
