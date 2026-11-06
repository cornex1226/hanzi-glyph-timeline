# -*- coding: utf-8 -*-
"""采集首屏书法横带用的公有领域书法作品。

只收公有领域（Public domain / PD-* / CC0）的文件，逐张记录作者、许可与
Commons 原页，写进 assets/bg/manifest.json，供前端随机挑选并做来源说明。

用法：
    python scripts/collect_backgrounds.py            # 采集
    python scripts/collect_backgrounds.py --dry-run  # 只看命中，不下载
"""
import argparse
import json
import os
import time
import urllib.parse
import urllib.request

UA = "hanzi-glyph-timeline/1.0 (educational; local research)"
API = "https://commons.wikimedia.org/w/api.php"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "bg")
MANIFEST = os.path.join(OUT, "manifest.json")
WIDTH = 1600

# slug -> 检索词（名字是给文件命名和说明用的）
WORKS = [
    ("lanting-xu",   "Lantingji Xu 蘭亭序"),
    ("ji-zhi-wen",   "祭姪文稿 顏真卿"),
    ("han-shi-tie",  "寒食帖 蘇軾"),
    ("bo-yuan-tie",  "伯遠帖 王珣"),
    ("ping-fu-tie",  "平復帖 陸機"),
    ("sang-luan-tie", "喪亂帖 王羲之"),
    ("zi-xu-tie",    "自敘帖 懷素"),
    ("shu-su-tie",   "蜀素帖 米芾"),
    ("song-feng-ge", "松風閣 黃庭堅"),
    ("jiu-hua-tie",  "韭花帖 楊凝式"),
]

PD_OK = ("public domain", "pd-old", "pd-art", "pd-us", "pd-1996", "cc0", "pd")


def api(params, retries=5):
    params = dict(params, format="json")
    url = API + "?" + urllib.parse.urlencode(params)
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=45) as fh:
                return json.loads(fh.read().decode("utf-8"))
        except Exception as exc:                                  # noqa: BLE001
            wait = 3 * (i + 1)
            print("  [重试 %d/%d] %s" % (i + 1, retries, exc))
            time.sleep(wait)
    return {}


def is_pd(meta):
    lic = (meta.get("LicenseShortName", {}).get("value") or "").strip().lower()
    if not lic:
        return False, ""
    return (lic in PD_OK) or lic.startswith("pd") or lic.startswith("public domain"), lic


def pick(title_hint):
    """在 Commons 里搜一件作品，返回 (文件名, imageinfo, license) 或 None。"""
    r = api({
        "action": "query", "generator": "search",
        "gsrsearch": title_hint, "gsrnamespace": "6", "gsrlimit": "12",
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": str(WIDTH),
    })
    pages = list(((r.get("query") or {}).get("pages") or {}).values())
    best = None
    for p in pages:
        name = p.get("title", "")
        if not name.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        ii = (p.get("imageinfo") or [{}])[0]
        if not ii:
            continue
        w = ii.get("width") or 0
        h = ii.get("height") or 1
        if w < 900:
            continue
        # 横带只收「够宽」的长卷：近方的整幅页面裁成 168px 高的条会拦腰切断字
        if w / float(h) < 2.2:
            continue
        ok, lic = is_pd(ii.get("extmetadata") or {})
        if not ok:
            continue
        score = min(w, 4000) + (600 if "jpg" in (ii.get("mime") or "") else 0)
        if best is None or score > best[0]:
            best = (score, name, ii, lic)
    if not best:
        return None
    return best[1], best[2], best[3]


def download(name, dest, src_w, src_h):
    # 让下载后的图至少有 ~220px 高，横带放大时不至于糊；再夹在 1400–3200 之间
    target_h = 220
    want = int(round(target_h * src_w / float(src_h or 1)))
    want = max(1400, min(3200, want))
    url = ("https://commons.wikimedia.org/wiki/Special:FilePath/"
           + urllib.parse.quote(name.replace("File:", "")) + "?width=%d" % want)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as fh:
        fh.write(r.read())
    return want


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)

    items, seen = [], set()
    for slug, hint in WORKS:
        print("[查] %s ← %s" % (slug, hint))
        got = pick(hint)
        if not got:
            print("   未找到公有领域图片，跳过")
            continue
        name, ii, lic = got
        if name in seen:
            print("   与前面重复（%s），跳过" % name)
            continue
        seen.add(name)
        meta = ii.get("extmetadata") or {}
        credit = (meta.get("Credit", {}).get("value") or "").strip()
        artist = (meta.get("Artist", {}).get("value") or "").strip()
        for tag in ("<", ">"):
            credit = credit.replace(tag, " ")
            artist = artist.replace(tag, " ")
        credit = " ".join(credit.split())[:160]
        artist = " ".join(artist.split())[:120]
        print("   命中 %s  (%s, %dx%d)" % (name, lic, ii.get("width", 0), ii.get("height", 0)))
        rec = {
            "slug": slug,
            "file": "assets/bg/%s.jpg" % slug,
            "commons_title": name,
            "license": lic,
            "artist": artist,
            "credit": credit,
            "description_url": ii.get("descriptionurl") or "",
            "width": ii.get("width"),
            "height": ii.get("height"),
        }
        if not args.dry_run:
            dest = os.path.join(OUT, slug + ".jpg")
            try:
                rec["download_width"] = download(name, dest, ii.get("width") or 0, ii.get("height") or 1)
                rec["bytes"] = os.path.getsize(dest)
                print("   已存 %s (%d B)" % (rec["file"], rec["bytes"]))
            except Exception as exc:                              # noqa: BLE001
                print("   下载失败：%s" % exc)
                continue
        items.append(rec)
        time.sleep(0.8)

    if args.dry_run:
        print("\n[dry-run] 命中 %d 张，未下载未写清单。" % len(items))
        return

    items.sort(key=lambda x: x["slug"])
    old = []
    if os.path.exists(MANIFEST):
        try:
            old = json.load(open(MANIFEST, encoding="utf-8")).get("items", [])
        except Exception:                                         # noqa: BLE001
            old = []
    merged = {it["slug"]: it for it in old}
    merged.update({it["slug"]: it for it in items})
    final = [merged[k] for k in sorted(merged)]
    manifest = {
        "generated_by": "scripts/collect_backgrounds.py",
        "source": "Wikimedia Commons（仅公有领域 / CC0）",
        "note": "首屏书法横带用图。全部为公有领域扫描件，著作权已失效；"
                "数字化者可能主张扫描件权利，故逐张标注来源与原页。",
        "width": WIDTH,
        "count": len(final),
        "items": final,
    }
    json.dump(manifest, open(MANIFEST, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    total = sum(it.get("bytes", 0) for it in final)
    print("\n[完成] %d 张，合计 %.2f MB -> %s"
          % (len(final), total / 1048576.0, os.path.relpath(MANIFEST, ROOT)))


if __name__ == "__main__":
    main()
