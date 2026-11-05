# -*- coding: utf-8 -*-
"""可行性探测：Commons 上「铭文拓片」类图片到底有多少，够不够扩采到 80 件。

只检索、不下载。把候选标题按「铭文类 / 器身展厅类 / 其他」粗分，
用于判断「只保留能看见铭文（可能含对应字形）的图」这条要求能做到什么规模。
"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request

API = "https://commons.wikimedia.org/w/api.php"
UA = "hanzi-glyph-timeline/1.0 (research; educational use)"

# 铭文类：标题里出现这些词，基本可以确定图上是文字（拓片/拓本/铭文/刻辞/石经拓）
TXT = re.compile(
    r"(inscription|rubbing|rubbings|拓|拓片|拓本|铭文|銘文|金文|甲骨|刻辞|刻辭|石经|石經|"
    r"classics? on stone|stele text|sutra text)", re.I)
# 器身/展厅类：标题出现这些词且不含上面的词，多半是器物全景照，看不到字
OBJ = re.compile(r"(museum|博物馆|博物館|collection|bronze|鼎|簋|盤|盘|卣|壺|壶|尊|器)", re.I)


def api(params, tries=5):
    p = {"format": "json", "formatversion": "2"}
    p.update(params)
    url = API + "?" + urllib.parse.urlencode(p)
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=45) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:                                   # noqa: BLE001
            last = e
            time.sleep(3 * (2 ** i))
    raise RuntimeError("Commons API 失败：%s" % last)


def search(q, n=14):
    d = api({"action": "query", "list": "search", "srsearch": q,
             "srnamespace": "6", "srlimit": str(n)})
    return [x["title"] for x in d.get("query", {}).get("search", [])]


TARGETS = [
    ("大盂鼎", ["大盂鼎 铭文", "Da Yu ding inscription"]),
    ("毛公鼎", ["毛公鼎 铭文", "Mao Gong ding inscription"]),
    ("散氏盤", ["散氏盤 拓", "San Shi pan inscription"]),
    ("大克鼎", ["大克鼎 铭文", "Da Ke ding inscription"]),
    ("利簋", ["利簋 铭文", "Li gui inscription"]),
    ("史牆盤", ["史墙盘 铭文", "Shi Qiang pan inscription"]),
    ("頌鼎", ["頌鼎 拓", "Song ding inscription"]),
    ("虢季子白盤", ["虢季子白盘 拓", "Guo Ji Zi Bai pan inscription"]),
    ("多友鼎", ["多友鼎 铭文", "Duo You ding inscription"]),
    ("九年衛鼎", ["九年衛鼎", "Wei ding inscription"]),
    ("大簋", ["大簋 铭文", "Da gui inscription"]),
    ("多宝塔碑", ["多宝塔碑 拓", "Duobao pagoda stele rubbing"]),
    ("颜勤礼碑", ["颜勤礼碑 拓", "Yan Qinli stele rubbing"]),
    ("曹全碑", ["曹全碑 拓", "Cao Quan bei rubbing"]),
    ("乙瑛碑", ["乙瑛碑 拓", "Yi Ying bei rubbing"]),
    ("石门颂", ["石门颂 拓", "Shimen song rubbing"]),
    ("张猛龙碑", ["张猛龙碑 拓", "Zhang Menglong bei rubbing"]),
    ("爨宝子碑", ["爨宝子碑", "Cuan Baozi stele"]),
]

tot_txt = tot_obj = 0
for name, qs in TARGETS:
    seen, txt, obj = [], [], []
    for q in qs:
        try:
            for t in search(q):
                if t in seen:
                    continue
                seen.append(t)
                if TXT.search(t):
                    txt.append(t)
                elif OBJ.search(t):
                    obj.append(t)
        except Exception as e:                                   # noqa: BLE001
            print("  !! %s 查询失败：%s" % (q, e))
        time.sleep(0.5)
    tot_txt += len(txt)
    tot_obj += len(obj)
    print("%-10s 候选 %2d  铭文类 %2d  器物类 %2d | %s"
          % (name, len(seen), len(txt), len(obj), (txt[0][:58] if txt else "—（无铭文类）")))

print("\n合计：18 个实物 → 铭文类 %d 张、器物类 %d 张（平均每件 %.1f 张铭文类）"
      % (tot_txt, tot_obj, tot_txt / len(TARGETS)))
