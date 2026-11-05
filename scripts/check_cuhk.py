# -*- coding: utf-8 -*-
"""校验 cuhk_glyphs.json：覆盖、缺图、分布。"""
import collections
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(ROOT, "docs", "data", "cuhk_glyphs.json")
IDX = os.path.join(ROOT, "docs", "data", "chain", "index.json")


def main():
    d = json.load(open(MAN, encoding="utf-8"))
    recs = d["records"]
    chars = [c["char"] for c in json.load(open(IDX, encoding="utf-8"))["chars"]]
    base = collections.Counter(x.get("base") or x["char"] for x in recs)
    print("记录数:", len(recs))
    miss = [c for c in chars if base.get(c, 0) == 0]
    print("53 字中无逐字图:", "".join(miss) if miss else "无")
    print("每字张数:")
    print("  " + "  ".join("%s%d" % (c, base.get(c, 0)) for c in chars))
    nofile = [x for x in recs if not x.get("local_file")]
    gone = [x["local_file"] for x in recs
            if x.get("local_file") and not os.path.exists(os.path.join(ROOT, x["local_file"]))]
    print("缺 local_file:", len(nofile), "| 盘上缺图:", len(gone), gone[:3])
    st = collections.Counter(x["stage"] for x in recs)
    print("阶段分布:", dict(st))
    size = sum(x.get("bytes", 0) for x in recs)
    print("体积: %.2f MB" % (size / 1048576.0))


if __name__ == "__main__":
    main()
