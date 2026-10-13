#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""调试用：抓取「水」字典页原文，落盘供检查「字源字形」区块结构。"""
import os
import re
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
url = "https://www.hanyuguoxue.com/zidian/zi-%d" % ord("水")
req = urllib.request.Request(url, headers={"User-Agent": UA})
with urllib.request.urlopen(req, timeout=60) as resp:
    raw = resp.read().decode("utf-8", "replace")
dest = os.path.join(ROOT, "research", "_debug_zi.html")
with open(dest, "w", encoding="utf-8") as fh:
    fh.write(raw)
print("bytes:", len(raw), "->", dest)
i = raw.find("字源字形")
print("idx:", i)
print(repr(raw[i - 200:i + 2500]))
