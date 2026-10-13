# -*- coding: utf-8 -*-
"""补充采集汉典 zdic.net 的「字源字形」图（第一图集 Commons ACC 之外的备份图源）。

为什么要单独一套：
  第一图集（Wikimedia Commons ACC）是公有领域，但覆盖不全 —— 隶书只有 2/13 字，
  「雷」完全没有图。汉典每字都给出 7 类「字源字形」图，正好能补上这些缺口。

授权注意（务必随图一起保留）：
  zdic.net 的 /terms/ 页面自述 CC0 1.0，但这些字形图是**重摹自《甲骨文编》
  《金文编》《说文解字》等现代字编**，其中多部字编仍有版权；此外其图片 CDN
  对无 Referer 的直连返回 403，说明站方并不期望被外链/批量取用。
  因此本脚本采集的图**只作为研究备份**，与 Commons 那套分开存放
  （docs/glyphs_zdic/），不得与公有领域图集混为一谈。

用法：
  python scripts/collect_zdic_glyphs.py            # 采集并下载
  python scripts/collect_zdic_glyphs.py --no-download
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
ZDIC_DIR = os.path.join(DOCS, "glyphs_zdic")
DATA_DIR = os.path.join(DOCS, "data")

PAGE = "https://zdic.net/hans/"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")

# 要采集的字（简体字头 + 必要的繁体/异体字头）
CHARS = ["金", "木", "水", "火", "土", "雷", "云", "人", "从", "草", "花", "孝",
         "学", "學", "從", "雲", "華", "艸",
         # ---- 第二批 40 字（+ 風馬車門 四个异体字头）----
         "日", "月", "风", "風", "雨", "山", "川", "石", "田", "邑",
         "目", "耳", "口", "手", "心", "牛", "马", "馬", "羊", "犬",
         "虎", "舟", "车", "車", "门", "門", "刀", "弓", "鼎", "禾",
         "米", "桑", "林", "一", "三", "四", "五", "十", "大", "女",
         "子", "父", "母", "家"]

# zdic 图目录 -> (阶段键, 中文阶段名, 时代说明, 时间轴排序)
ZDIC_STAGE = {
    "jiaguwen":  ("oracle",      "甲骨文",       "商代·甲骨刻辞", 10),
    "jinwen":    ("bronze",      "金文",         "商周·青铜器铭文", 20),
    "chuwenzi":  ("chuwenzi",    "战国文字（楚）", "战国·楚系文字", 32),
    "qinwenzi":  ("qinwenzi",    "战国文字（秦）", "战国·秦系文字", 33),
    "chuanchao": ("chuanchao",   "传抄古文",     "后世传抄的战国古文", 45),
    "xiaozhuan": ("seal",        "小篆",         "《说文解字》小篆", 50),
    "swdz":      ("shuowen",     "说文篆",       "《说文解字》大小徐本篆体", 51),
    "lishu":     ("clerical",    "隶书",         "秦汉隶书", 60),
    "kai":       ("kaishu",      "楷书",         "魏晋以后楷书", 70),
    "kxzd":      ("kangxi",      "康熙字典体",   "《康熙字典》刻本字体", 72),
}

# 只取这些目录下的图；song/ 里 20024.svg 之类是所有字共用的占位图，一律不要
URL_RE = re.compile(
    r"https://img\.zdic\.net/(?:zy/([a-z]+)|xz/([a-z]+)|kai/([a-z]+)|kxzd)/"
    r"([0-9A-Fa-f_]+\.(?:svg|gif|png))"
)

LICENSE_NOTE = ("汉典 zdic.net 图片。/terms/ 自述 CC0 1.0，但该图重摹自《甲骨文编》"
                "《金文编》《说文解字》等现代字编（部分仍有版权），且站方 CDN 对无 "
                "Referer 直连返回 403。仅作研究备份，勿视作公有领域素材。")


def fetch(url, referer=None, timeout=60):
    headers = {"User-Agent": UA,
               "Accept": "image/avif,image/webp,image/svg+xml,image/*,*/*;q=0.8"}
    if referer:
        headers["Referer"] = referer
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def collect_page(char, retries=3):
    """抓一个字头页，返回 [(cat, filename, url)]。"""
    page_url = PAGE + urllib.parse.quote(char)
    delay = 3.0
    for attempt in range(retries):
        try:
            html = fetch(page_url).decode("utf-8", "replace")
            break
        except Exception as exc:  # noqa: BLE001
            print("[WARN] 页面抓取失败 %s: %s" % (char, exc), file=sys.stderr)
            time.sleep(delay)
            delay *= 2
    else:
        return page_url, []

    found = []
    seen = set()
    for m in URL_RE.finditer(html):
        zy, xz, kai, fname = m.group(1), m.group(2), m.group(3), m.group(4)
        if zy:
            cat, subdir = zy, "zy/" + zy
        elif xz == "swdz":
            cat, subdir = "swdz", "xz/swdz"
        elif kai == "cn":
            cat, subdir = "kai", "kai/cn"
        elif kai:
            continue  # kai/hk, kai/tw ... 同字形不同字体，不要
        else:
            cat, subdir = "kxzd", "kxzd"
        if cat not in ZDIC_STAGE:
            continue
        key = (cat, fname)
        if key in seen:
            continue
        seen.add(key)
        found.append((cat, fname, "https://img.zdic.net/%s/%s" % (subdir, fname)))
    found.sort()
    return page_url, found


def download(url, dest, referer, retries=3):
    delay = 3.0
    for attempt in range(retries):
        try:
            blob = fetch(url, referer=referer)
            if not blob:
                raise RuntimeError("空响应")
            with open(dest, "wb") as fh:
                fh.write(blob)
            return len(blob)
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                raise  # 站方页面列了但 CDN 上没有，重试无意义
            if attempt == retries - 1:
                raise
            print("      [重试 %d/%d] %s" % (attempt + 1, retries, exc),
                  file=sys.stderr, flush=True)
            time.sleep(delay)
            delay *= 2
        except Exception as exc:  # noqa: BLE001
            if attempt == retries - 1:
                raise
            print("      [重试 %d/%d] %s" % (attempt + 1, retries, exc),
                  file=sys.stderr, flush=True)
            time.sleep(delay)
            delay *= 2
    raise RuntimeError("下载失败 %s" % url)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-download", action="store_true")
    args = ap.parse_args()

    os.makedirs(DATA_DIR, exist_ok=True)
    manifest = {
        "source": "汉典 zdic.net「字源字形」",
        "source_url": "https://zdic.net/",
        "generated_by": "scripts/collect_zdic_glyphs.py",
        "role": "补充图源（第一图集是 docs/glyphs/ 的 Commons ACC，公有领域）",
        "license_note": LICENSE_NOTE,
        "caveat": ("汉典图同样是依字编重绘的摹写，不是文物照片；"
                   "不得标注为具体甲骨片、青铜器、简牍编号。"),
        "records": [],
    }

    for char in CHARS:
        page_url, items = collect_page(char)
        print("[%s] %s -> %d 张（%s）" % (
            char, page_url, len(items),
            "、".join(sorted({c for c, _, _ in items})) or "无"), flush=True)
        for cat, fname, url in items:
            stage_key, stage_cn, era, order = ZDIC_STAGE[cat]
            dest_dir = os.path.join(ZDIC_DIR, stage_key)
            os.makedirs(dest_dir, exist_ok=True)
            base = os.path.splitext(fname)[0]
            ext = os.path.splitext(fname)[1]
            dest = os.path.join(dest_dir, "%s-%s-%s%s" % (char, cat, base, ext))
            rel = os.path.relpath(dest, ROOT).replace("\\", "/")
            size = None
            if os.path.exists(dest):
                size = os.path.getsize(dest)
            elif not args.no_download:
                try:
                    size = download(url, dest, referer=page_url)
                    time.sleep(0.7)
                except Exception as exc:  # noqa: BLE001
                    print("[WARN] 下载失败 %s: %s" % (url, exc), file=sys.stderr)
                    continue
            manifest["records"].append({
                "char": char,
                "zdic_cat": cat,
                "stage_key": stage_key,
                "stage": stage_cn,
                "era": era,
                "timeline_order": order,
                "local_file": rel if os.path.exists(dest) else None,
                "file_bytes": size,
                "source_page": page_url,
                "image_url": url,
                "license_note": LICENSE_NOTE,
                "tracing_not_artifact": True,
            })
        time.sleep(1.2)

    out = os.path.join(DATA_DIR, "zdic_glyphs.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    print("\n[完成] 落盘 %d 条 -> %s" % (len(manifest["records"]), out))

    by_char = {}
    for r in manifest["records"]:
        by_char.setdefault(r["char"], set()).add(r["stage"])
    for char in CHARS:
        print("  %s : %s" % (char, "、".join(sorted(by_char.get(char, set()))) or "（无）"))


if __name__ == "__main__":
    main()
