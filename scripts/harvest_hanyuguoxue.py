#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从「汉语国学」(hanyuguoxue.com) 的字典页抓取「字源字形」刻录表，
用于核实某字在哪些出土材料／碑刻／石经／字书中实际出现过。

输出：
  research/hanyuguoxue_zixing.json   结构化：（字, 时代, 字体/载体, 出版物/篇名）
  research/hanyuguoxue_zixing.md     人读表格

用法：python scripts/harvest_hanyuguoxue.py
"""
import html
import json
import os
import re
import sys
import time
import urllib.request

CHARS = list("金木水火土雷云人从草花孝学")
# 正体字另有条目，一并取（學/雲/從/草 等）
EXTRA = ["學", "雲", "從", "艸", "華"]
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "research")

# 每条记录形如：
#   <p><span class=img><img alt=水(甲骨文·商·𠂤组) class=lazyload
#        data-src=https://.../1.png></span> <span class=period>商</span>
#        <span class=style>甲骨文</span> <span class=source>𠂤组</span></p>
ROW = re.compile(r"<p>(?P<body>(?:(?!</p>).)*?)</p>", re.S)
SPAN = re.compile(r"<span class=(?P<cls>period|style|source)>(?P<val>.*?)</span>", re.S)
IMG = re.compile(r'data-src=(?P<src>[^ >]+)')
TAG = re.compile(r"<[^>]+>")


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", "replace")


def clean(text):
    text = TAG.sub(" ", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def parse(char, raw):
    """切出「字源字形」区块，返回 [ {period, style, source, img} ]。"""
    m = re.search(r"字源字形", raw)
    if not m:
        return []
    seg = raw[m.end():]
    nxt = re.search(r"</div></div></div>", seg)   # card 结束
    if nxt:
        seg = seg[:nxt.start()]
    rows = []
    for r in ROW.finditer(seg):
        body = r.group("body")
        spans = {s.group("cls"): clean(s.group("val"))
                 for s in SPAN.finditer(body)}
        if not spans.get("style"):
            continue
        img = IMG.search(body)
        rows.append({
            "period": spans.get("period", ""),
            "style": spans.get("style", ""),
            "source": spans.get("source", ""),
            "img": img.group("src") if img else "",
        })
    return rows


def main():
    os.makedirs(OUT, exist_ok=True)
    data, md = {}, []
    for char in CHARS + EXTRA:
        url = "https://www.hanyuguoxue.com/zidian/zi-%d" % ord(char)
        try:
            rows = parse(char, fetch(url))
        except Exception as exc:  # noqa: BLE001
            print("[WARN] %s 失败: %s" % (char, exc), file=sys.stderr)
            rows = []
        data[char] = {"url": url, "rows": rows}
        print("%s -> %d 条" % (char, len(rows)), flush=True)
        md.append("### %s\n\n来源：%s\n\n| 时代 | 字体/载体 | 具体出处 | 图片 |\n"
                  "| --- | --- | --- | --- |" % (char, url))
        for r in rows:
            md.append("| %s | %s | %s | %s |"
                      % (r["period"], r["style"], r["source"], r["img"]))
        md.append("")
        time.sleep(1.0)

    with open(os.path.join(OUT, "hanyuguoxue_zixing.json"), "w",
              encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT, "hanyuguoxue_zixing.md"), "w",
              encoding="utf-8") as fh:
        fh.write("# 汉语国学「字源字形」刻录表\n\n"
                 "抓取自 https://www.hanyuguoxue.com/zidian/ 各字字典页。\n\n"
                 + "\n".join(md))
    print("\n[完成] %s" % os.path.join(OUT, "hanyuguoxue_zixing.md"))


if __name__ == "__main__":
    main()
