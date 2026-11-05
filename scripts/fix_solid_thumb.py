# -*- coding: utf-8 -*-
"""修单张字形图：Commons 的 PNG 缩放器会把 LA（灰度+alpha）图压成纯黑，
这里改为「直接取原图」，并把情况记进清单的 thumb_fallback 字段。

用法：python scripts/fix_solid_thumb.py --char 車 --stage kaishu
"""
import argparse
import json
import os
import urllib.parse
import urllib.request

UA = "hanzi-glyph-timeline/1.0 (research; https://github.com/cornex1226/hanzi-glyph-timeline)"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(ROOT, "docs", "data", "commons_glyphs.json")

NOTE = ("原图（%d×%d，%s）；Commons 的缩略图服务把这幅灰度+透明通道的 PNG 压成纯黑"
        "（250px 缩略图只有 372 B、整张 RGB=0），故不用 ?width= 缩略图，直接取原文件")


def fetch(url, timeout=90):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    return urllib.request.urlopen(req, timeout=timeout).read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--char", required=True)
    ap.add_argument("--stage", default="kaishu")
    args = ap.parse_args()

    recs = json.load(open(MAN, encoding="utf-8"))
    hit = [r for r in recs["records"]
           if r["stage_key"] == args.stage and args.char in r["commons_title"]]
    if not hit:
        raise SystemExit("清单里找不到 %s / %s" % (args.char, args.stage))

    for r in hit:
        title = r["commons_title"].split(":", 1)[1]
        w = r.get("width") or 300
        url = ("https://commons.wikimedia.org/wiki/Special:FilePath/"
               + urllib.parse.quote(title) + "?width=%d" % w)
        data = fetch(url)
        dest = os.path.join(ROOT, r["local_file"])
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as fh:
            fh.write(data)
        r["file_bytes"] = len(data)
        r["local_pixel_width"] = w
        r["local_pixel_height"] = r.get("height") or w
        r["thumb_url"] = url
        r["thumb_fallback"] = NOTE % (w, r.get("height") or w, r.get("mime", ""))
        print("[修] %-24s %6d B  ←  %s" % (r["local_file"], len(data), title))

    json.dump(recs, open(MAN, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("[写出]", MAN)


if __name__ == "__main__":
    main()
