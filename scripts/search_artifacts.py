# -*- coding: utf-8 -*-
"""为「实物对照」逐个器物/碑刻在 Wikimedia Commons 里检索候选文件，只打印，不下载。

用途：collect_artifacts.py 第一轮用了较宽松的评分，抓回过若干张同名/无关图
（例如把 Coahuilla Indian family 当散氏盤拓片、把毛公鼎全形拓当靜卣）。
本脚本把候选标题直接摊出来，便于人工挑准，挑好后写进 refine_artifacts.py 的 CHOICES。

用法：
  python scripts/search_artifacts.py            # 查默认的 9 项缺口
  python scripts/search_artifacts.py 班簋 张迁碑  # 只查指定项
"""
import json
import sys
import time
import urllib.parse
import urllib.request

API = "https://commons.wikimedia.org/w/api.php"
UA = "hanzi-glyph-timeline/1.0 (research; educational use)"

# 需要补查的 9 项：名称 -> 若干检索式
RETRY = {
    "班簋": ["班簋", "Ban gui bronze", "班殷"],
    "靜卣": ["靜卣", "Jing you bronze", "静卣"],
    "我方鼎": ["我方鼎", "Wo fang ding", "我鼎"],
    "史獸鼎": ["史獸鼎", "史兽鼎", "师兽鼎", "Shi shou ding"],
    "同簋蓋": ["同簋", "Tong gui bronze", "同簋蓋"],
    "倗生簋": ["倗生簋", "倗生", "Pengsheng gui"],
    "開成石經": ["Kaicheng Stone Classics", "开成石经", "開成石經"],
    "張遷碑": ["Zhang Qian bei", "张迁碑", "張遷碑"],
    "衡方碑": ["Hengfang bei", "衡方碑", "Heng Fang bei"],
}


def api(params, tries=5):
    p = {"format": "json"}
    p.update(params)
    url = API + "?" + urllib.parse.urlencode(p)
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=45) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # 429 / 5xx / 非 JSON
            if i == tries - 1:
                print("      [放弃] %s: %s" % (p.get("gsrsearch"), e))
                return None
            time.sleep(5 * (2 ** i))
    return None


def search(q, limit=8):
    d = api({"action": "query", "generator": "search", "gsrsearch": q,
             "gsrnamespace": 6, "gsrlimit": limit, "prop": "imageinfo",
             "iiprop": "url|size|mime|extmetadata"})
    if not d or "query" not in d:
        return []
    out = []
    for pid, page in d["query"]["pages"].items():
        ii = (page.get("imageinfo") or [{}])[0]
        em = ii.get("extmetadata") or {}
        lic = (em.get("LicenseShortName") or {}).get("value") or "?"
        out.append({
            "title": page["title"].replace("File:", ""),
            "w": ii.get("width"), "h": ii.get("height"),
            "lic": lic, "mime": ii.get("mime", ""),
            "credit": ((em.get("Credit") or {}).get("value") or ""),
        })
    return out


def main():
    only = sys.argv[1:]
    targets = {k: v for k, v in RETRY.items() if not only or k in only}
    for name, queries in targets.items():
        print("\n=== %s ===" % name)
        seen = set()
        for q in queries:
            print("  [检索] %s" % q)
            for it in search(q):
                if it["title"] in seen:
                    continue
                seen.add(it["title"])
                if not it["mime"].startswith("image/"):
                    continue
                print("    - %-62s %5sx%-5s %-18s" % (it["title"][:62], it["w"], it["h"], it["lic"][:18]))
            time.sleep(0.6)
        if not seen:
            print("    （无候选）")


if __name__ == "__main__":
    main()
