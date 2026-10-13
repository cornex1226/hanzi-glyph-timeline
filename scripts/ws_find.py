#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""维基文库检索：为碑帖/经帖寻找正确的页面标题。"""
import json
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36"}

QUERIES = [
    "黃庭經 上有黃庭下關元",
    "太上黃庭內景玉經",
    "宣示表 尚書宣示孫權所求",
    "薦季直表 臣繇言臣自遭遇先帝",
    "樂毅論 世人多以樂毅不時拔莒即墨",
    "張猛龍碑 君諱猛龍",
    "始平公造像記 比丘慧成",
    "開成石經",
    "孝經 開宗明義章",
    "多寶塔碑 岑勛",
]


def srch(q, limit=8):
    u = ("https://zh.wikisource.org/w/api.php?action=query&list=search&srsearch="
         + urllib.parse.quote(q) + "&srlimit=%d&format=json" % limit)
    r = urllib.request.Request(u, headers=UA)
    return json.loads(urllib.request.urlopen(r, timeout=60).read().decode("utf-8", "replace"))


def clean(s):
    return (s.replace('<span class="searchmatch">', "[")
             .replace("</span>", "]"))


for q in QUERIES:
    print("Q:", q)
    try:
        d = srch(q)
        hits = d.get("query", {}).get("search", [])
        if not hits:
            print("   (无结果)")
        for h in hits[:7]:
            print("   *", h["title"], "|", clean(h.get("snippet", ""))[:70])
    except Exception as exc:  # noqa: BLE001
        print("   FAIL", exc)
    print()
    time.sleep(0.5)
