# -*- coding: utf-8 -*-
"""按 Commons 精确标题补几张背景图，并合并进 assets/bg/manifest.json。

与 collect_backgrounds.py 的区别：那个靠检索词 + 打分猜图，这个直接指定标题，
适合「已经挑好是哪一件」的情况。

用法：
    python scripts/add_backgrounds_by_title.py
"""
import html
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)

ROOT = r"D:\DSHworkplace\website"
BG_DIR = os.path.join(ROOT, "assets", "bg")
MANIFEST = os.path.join(BG_DIR, "manifest.json")
API = "https://commons.wikimedia.org/w/api.php"
UA = "hanzi-glyph-timeline/1.0 (personal study project; low-rate)"

# slug, Commons 标题, 说明
SPEC = [
    ("da-yu-ding-ming", "File:Da Yu ding transcription.jpg", "大盂鼎铭文（西周早期，金文）"),
    ("da-ke-ding-ming", "File:Da Ke ding inscription.jpg", "大克鼎铭文（西周中期，金文）"),
    ("qin-zhao-ban", "File:Edict bronze standard weight Qin dynasty.jpg", "秦诏版（秦，小篆）"),
]

PD_OK = {"public domain", "pd", "cc0", "public domain mark 1.0"}


def clean(s):
    if not s:
        return ""
    s = re.sub(r"<[^>]+>", "", str(s))
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()[:300]


def api(params, tries=5):
    params = dict(params)
    params.setdefault("format", "json")
    params.setdefault("formatversion", "2")
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:                                   # noqa: BLE001
            if i == tries - 1:
                raise
            print("   ! 重试", e)
            time.sleep(4 * (i + 1))


def info(title):
    d = api({"action": "query", "titles": title, "prop": "imageinfo",
             "iiprop": "url|size|mime|extmetadata"})
    pages = d.get("query", {}).get("pages", [])
    if not pages or "imageinfo" not in pages[0]:
        raise SystemExit("找不到：" + title)
    return pages[0]["imageinfo"][0]


def main():
    os.makedirs(BG_DIR, exist_ok=True)
    man = json.load(io.open(MANIFEST, encoding="utf-8"))
    by_slug = {it["slug"]: it for it in man["items"]}

    for slug, title, _desc in SPEC:
        ii = info(title)
        w, h = ii["width"], ii["height"]
        md = ii.get("extmetadata") or {}
        lic = clean((md.get("LicenseShortName") or {}).get("value") or "")
        if lic.lower() not in PD_OK:
            print("[跳过] %s 许可不是 PD/CC0：%s" % (title, lic))
            continue
        dw = max(1400, min(3200, round(220 * w / h)))
        url = ("https://commons.wikimedia.org/wiki/Special:FilePath/"
               + urllib.parse.quote(title[5:]) + "?width=%d" % dw)
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=90) as r:
            data = r.read()
            ctype = r.headers.get("Content-Type", "")
        ext = "png" if "png" in ctype else "jpg"
        dest = os.path.join(BG_DIR, "%s.%s" % (slug, ext))
        io.open(dest, "wb").write(data)
        by_slug[slug] = {
            "slug": slug,
            "file": "assets/bg/%s.%s" % (slug, ext),
            "commons_title": title,
            "license": lic,
            "artist": clean((md.get("Artist") or {}).get("value") or ""),
            "credit": clean((md.get("Credit") or {}).get("value") or ""),
            "description_url": ii.get("descriptionurl") or "",
            "width": w, "height": h,
            "download_width": dw,
            "bytes": len(data),
            "note": _desc,
        }
        print("[%s] %dx%d 比例 %.2f → 下载宽 %d，%.1f KB  %s"
              % (slug, w, h, w / h, dw, len(data) / 1024.0, lic))
        time.sleep(1.2)

    man["items"] = sorted(by_slug.values(), key=lambda x: x["slug"])
    man["count"] = len(man["items"])
    total = sum(it["bytes"] for it in man["items"])
    io.open(MANIFEST, "w", encoding="utf-8", newline="\n").write(
        json.dumps(man, ensure_ascii=False, indent=1) + "\n")
    print("\n[完成] %d 张，共 %.2f MB" % (man["count"], total / 1048576.0))
    for it in man["items"]:
        print("  %-20s %s  %dx%d" % (it["slug"], it["license"], it["width"], it["height"]))


if __name__ == "__main__":
    main()
