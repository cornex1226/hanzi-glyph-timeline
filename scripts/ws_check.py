#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从维基文库 (zh.wikisource.org) 抓取碑帖原文，按 13 字核实「某字是否见于该帖/碑」。
输出 research/wikisource_hits.md
"""
import json
import os
import re
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "research", "wikisource_hits.md")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36")

# 目标 13 字（含正/异体，用于匹配）
TARGETS = {
    "金": ["金"], "木": ["木"], "水": ["水"], "火": ["火", "灬"], "土": ["土"],
    "雷": ["雷", "靁"], "云": ["云", "雲"], "人": ["人"], "从": ["从", "從"],
    "草": ["草", "艸"], "花": ["花", "華"], "孝": ["孝"], "学": ["学", "學"],
}

WORKS = [
    # (标签, 维基文库页面名, 载体性质)
    ("九成宫醴泉铭", "九成宮醴泉碑銘", "唐碑·原石"),
    ("多宝塔碑", "西京千福寺多寶佛塔感應碑", "唐碑·原石"),
    ("颜勤礼碑", "顏勤禮碑", "唐碑·原石"),
    ("玄秘塔碑", "玄秘塔碑", "唐碑·原石"),
    ("雁塔圣教序", "大唐三藏聖教序", "唐碑·原石"),
    ("张猛龙碑", "張猛龍碑", "北魏碑·原石"),
    ("始平公造像记", "始平公造像記", "北魏碑·原石"),
    ("黄庭经", "黃庭經", "刻帖/小楷传本"),
    ("乐毅论", "樂毅論", "刻帖/小楷传本"),
    ("宣示表", "宣示表", "摹刻"),
    ("荐季直表", "薦季直表", "摹刻"),
    ("开成石经", "開成石經", "唐石经·原石"),
]


def api_wikitext(title):
    url = ("https://zh.wikisource.org/w/api.php?action=query&prop=revisions"
           "&rvprop=content&rvslots=main&format=json&redirects=1&titles="
           + urllib.parse.quote(title))
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    pages = data.get("query", {}).get("pages", {})
    for _pid, page in pages.items():
        if "missing" in page:
            return None
        try:
            return page["revisions"][0]["slots"]["main"]["*"]
        except (KeyError, IndexError):
            return None
    return None


def strip_wiki(text):
    text = re.sub(r"\{\{[^{}]*\}\}", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\[\[([^\]|]*\|)?", "", text).replace("]]", " ")
    text = text.replace("'''", "").replace("''", "")
    return text


def main():
    lines = ["# 维基文库碑帖原文用字核实", "",
             "方法：抓取维基文库该碑/帖的原文（`action=query&prop=revisions`），",
             "对目标 13 字（含正体/异体）做字面检索；凡命中即记下首次出现位置前后 12 字上下文。",
             "**注意**：维基文库所收为通行录文，用于判断「该字是否见于该碑文字内容」，",
             "不等于对拓本原石逐字校勘。", ""]
    for label, title, kind in WORKS:
        try:
            raw = api_wikitext(title)
        except Exception as exc:  # noqa: BLE001
            lines.append("## %s（%s）" % (label, kind))
            lines.append("")
            lines.append("- 抓取失败：%s" % exc)
            lines.append("")
            continue
        if raw is None:
            lines.append("## %s（%s）" % (label, kind))
            lines.append("")
            lines.append("- 维基文库未收录该页（`%s`）→ 未能核实" % title)
            lines.append("")
            continue
        body = strip_wiki(raw)
        lines.append("## %s（%s）" % (label, kind))
        lines.append("")
        lines.append("- 维基文库页：https://zh.wikisource.org/wiki/%s" % urllib.parse.quote(title))
        lines.append("- 录文总字数（去维基标记后）：%d" % len(body))
        hits, misses = [], []
        for ch, variants in TARGETS.items():
            found = None
            for v in variants:
                i = body.find(v)
                if i >= 0:
                    found = (v, body[max(0, i - 12):i + 13])
                    break
            if found:
                hits.append("- **%s**（作「%s」）：…%s…" % (ch, found[0], found[1].strip()))
            else:
                misses.append(ch)
        if hits:
            lines.append("- 实见字：")
            lines.extend("  " + h for h in hits)
        if misses:
            lines.append("- 未见字：%s" % "、".join(misses))
        lines.append("")
        time.sleep(0.6)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print("->", OUT)
    print("\n".join(lines[:40]))


if __name__ == "__main__":
    main()
