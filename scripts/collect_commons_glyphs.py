#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从 Wikimedia Commons 的 ACC（Ancient Chinese Characters，Richard Sears 系统）
批量采集汉字各阶段古文字形图片，并抽取每个文件的授权与出处元数据。

输出：
  docs/glyphs/<stage>/<原始文件名>      字形图片（公有领域）
  docs/data/commons_glyphs.json         结构化清单（含授权、直链、可追溯性标注）
  docs/data/commons_inventory.json      每字发现的全部 ACC 文件名（含未采用的）
  docs/data/commons_files_raw.json      原始 API imageinfo 记录（审计用）

用法：
  python scripts/collect_commons_glyphs.py            # 全流程
  python scripts/collect_commons_glyphs.py --no-download   # 只枚举+元数据，不下载

重要事实（不可在网站上写错）：
  这些 SVG 是依据印刷字编（《說文解字》《六書通》《金文编》《續甲骨文编》）
  重绘的**摹写（tracing）**，不是任何具体文物的照片/拓片。
  因此本脚本给每条记录写入 tracing_not_artifact=True 与 trace_source 字段，
  且禁止把任何著录号（合/集成/…）归给这些图。
"""
import argparse
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

# 目标字（用户指定，简体写法） -> 实际应在 Commons 搜索的字形前缀
TARGETS = {
    "金": ["金"],
    "木": ["木"],
    "水": ["水"],
    "火": ["火"],
    "土": ["土"],
    "雷": ["雷"],
    "云": ["云", "雲"],
    "人": ["人"],
    "从": ["从", "從"],
    "草": ["草"],
    "花": ["花", "華"],
    "孝": ["孝"],
    "学": ["学", "學"],
    # ---- 第二批 40 字（天文山川 / 人体 / 动物 / 器物 / 植物 / 数字 / 人伦）----
    "日": ["日"], "月": ["月"], "风": ["风", "風"], "雨": ["雨"], "山": ["山"],
    "川": ["川"], "石": ["石"], "田": ["田"], "邑": ["邑"], "目": ["目"],
    "耳": ["耳"], "口": ["口"], "手": ["手"], "心": ["心"], "牛": ["牛"],
    "马": ["马", "馬"], "羊": ["羊"], "犬": ["犬"], "虎": ["虎"], "舟": ["舟"],
    "车": ["车", "車"], "门": ["门", "門"], "刀": ["刀"], "弓": ["弓"], "鼎": ["鼎"],
    "禾": ["禾"], "米": ["米"], "桑": ["桑"], "林": ["林"], "一": ["一"],
    "三": ["三"], "四": ["四"], "五": ["五"], "十": ["十"], "大": ["大"],
    "女": ["女"], "子": ["子"], "父": ["父"], "母": ["母"], "家": ["家"],
}
TARGET_CHARS = list(TARGETS)

API = "https://commons.wikimedia.org/w/api.php"
UA = ("HanziGlyphTimeline/0.1 (local research project; "
      "contact: local user; python-urllib)")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
GLYPH_DIR = os.path.join(DOCS, "glyphs")
DATA_DIR = os.path.join(DOCS, "data")
CACHE = os.path.join(DATA_DIR, "acc_enumeration.json")

# 阶段键（文件名 "-" 分段的第一段） -> (中文阶段名, 时代说明, 时间轴排序)
STAGE_INFO = {
    "oracle":   ("甲骨文", "商代·甲骨刻辞（摹写）", 10),
    "bronze":   ("金文", "商周·青铜器铭文（摹写）", 20),
    "slip":     ("简牍", "战国秦汉简牍（摹写）", 30),
    "silk":     ("帛书", "战国秦汉帛书（摹写）", 31),
    "bigseal":  ("大篆", "籀文／大篆（摹写）", 40),
    "seal":     ("小篆", "《说文解字》小篆（摹写）", 50),
    "clerical": ("隶书", "秦汉隶书（摹写）", 60),
    "hanjian":  ("汉简", "汉代简牍（摹写）", 61),
    "kaishu":   ("楷书", "魏晋以后楷书", 70),
    "kai":      ("楷书", "楷书（开成石经体）", 71),
    "mingti":   ("楷书", "明清刻本（康熙字典体）", 72),
}
# 版式/配色类，不是独立字形，跳过
SKIP_STAGE_KEYS = {"bw", "red", "jbw", "jbw2", "sheng", "zhuan", "trad", "simp",
                   "base", "PRC", "roc", "jred"}

# 摹写底层字编（据 Commons:Ancient Chinese characters/Richard Sears Agreement，
# Richard Sears 2011-04-21 陈述）
TRACE_SOURCE = ("ShuoWenJieZi《說文解字》(徐鉉 987 本, 篆书主库 11,109 字) / "
                "LioShuTong《六書通》(明, 扩展篆书 38,596 字) / "
                "JinWenBian《金文编》(容庚, 金文 24,223 字) / "
                "XuJaGuWenBian《續甲骨文编》(金祥恒, 甲骨文 31,876 字)")

CATALOGUE_PATTERNS = [
    (r"合\s*(\d+)", "甲骨文合集"),
    (r"乙\s*(\d+)", "殷虚文字乙编"),
    (r"甲\s*(\d+)", "殷虚文字甲编"),
    (r"丙\s*(\d+)", "殷虚文字丙编"),
    (r"前\s*(\d+\.\d+)", "殷虚书契前编"),
    (r"后\s*(\d+\.\d+)", "殷虚书契后编"),
    (r"菁\s*(\d+\.\d+)", "殷虚书契菁华"),
    (r"粹\s*(\d+)", "殷契粹编"),
    (r"佚\s*(\d+)", "殷契佚存"),
    (r"掇\s*(\d+)", "甲骨缀合编"),
    (r"京津\s*(\d+)", "战后京津新获甲骨集"),
    (r"集成\s*(\d+)", "殷周金文集成"),
    (r"宁沪\s*(\d+)", "战后宁沪新获甲骨集"),
    (r"存\s*(\d+\.\d+)", "甲骨续存"),
    (r"屯南\s*(\d+)", "小屯南地甲骨"),
    (r"英\s*(\d+)", "英国所藏甲骨集"),
]

_last_call = [0.0]


def api(params, retries=8, pace=1.2):
    """带全局节流与 429/503 指数退避的 API 调用。"""
    params = dict(params)
    params["format"] = "json"
    url = API + "?" + urllib.parse.urlencode(params)
    delay = 3.0
    last = None
    for attempt in range(retries):
        gap = time.time() - _last_call[0]
        if gap < pace:
            time.sleep(pace - gap)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as resp:
                _last_call[0] = time.time()
                body = resp.read().decode("utf-8", "replace")
            try:
                data = json.loads(body)
            except json.JSONDecodeError:
                raise RuntimeError("非 JSON 响应（疑似限流）: %s" % body[:200])
            if "error" in data:
                raise RuntimeError("API error: %s" % json.dumps(
                    data["error"], ensure_ascii=False)[:300])
            return data
        except urllib.error.HTTPError as exc:
            last = exc
            _last_call[0] = time.time()
            if exc.code in (429, 503, 502, 504):
                print("    [限流 HTTP %d] %ds 后重试…" % (exc.code, int(delay)),
                      file=sys.stderr, flush=True)
                time.sleep(delay)
                delay = min(delay * 2, 90)
                continue
            time.sleep(1.5)
        except Exception as exc:  # noqa: BLE001
            last = exc
            _last_call[0] = time.time()
            print("    [重试 %d/%d] %s" % (attempt + 1, retries, exc),
                  file=sys.stderr, flush=True)
            time.sleep(min(2.0 * (attempt + 1), 30))
    raise RuntimeError("API 请求失败 %s: %s" % (url, last))


def list_files_for_prefix(prefix):
    """枚举 Commons 上以 prefix 开头的文件名（含后缀段）。"""
    names, cont = [], None
    while True:
        p = {"action": "query", "list": "allimages",
             "aiprefix": prefix, "ailimit": "500"}
        if cont:
            p["aicontinue"] = cont
        data = api(p)
        for item in data.get("query", {}).get("allimages", []):
            names.append(item["name"])
        cont = data.get("continue", {}).get("aicontinue")
        if not cont:
            break
    return names


def imageinfo(names):
    """names: 不含 File: 前缀的纯文件名列表。返回 {title: imageinfo}。"""
    out = {}
    titles = ["File:" + n for n in names]
    for i in range(0, len(titles), 40):
        batch = titles[i:i + 40]
        data = api({"action": "query", "titles": "|".join(batch),
                    "prop": "imageinfo",
                    "iiprop": "url|size|mime|extmetadata"})
        pages = data.get("query", {}).get("pages", {})
        got = 0
        for page in pages.values():
            info = (page.get("imageinfo") or [{}])[0]
            if info.get("url"):
                out[page.get("title", "")] = info
                got += 1
        print("    [元数据] 批 %d：%d/%d 命中" % (i // 40 + 1, got, len(batch)),
              flush=True)
    return out


def plain(value):
    if not value:
        return ""
    text = re.sub(r"<[^>]+>", " ", str(value))
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def extract_catalogues(*texts):
    found = []
    blob = " ".join(texts)
    for pattern, book in CATALOGUE_PATTERNS:
        for num in re.findall(pattern, blob):
            entry = "%s %s" % (book, num)
            if entry not in found:
                found.append(entry)
    return found


def parse_suffix(filename, prefix_char):
    """返回 (stage_key, variant) 或 None。"""
    stem = filename.rsplit(".", 1)[0]
    if not stem.startswith(prefix_char + "-"):
        return None
    rest = stem[len(prefix_char) + 1:]
    if not rest:
        return None
    parts = rest.split("-")
    return parts[0], ("-".join(parts[1:]) if len(parts) > 1 else "")


def ext_for(mime, filename):
    if "svg" in (mime or ""):
        return "svg"
    if "png" in (mime or ""):
        return "png"
    return filename.rsplit(".", 1)[-1].lower()


THUMB_ENDPOINT = "https://commons.wikimedia.org/wiki/Special:FilePath/"
THUMB_WIDTH = 1000
WIDTH_LADDER = (1000, 700, 500, 300, 250, 200, 150)


def png_size(path):
    """读 PNG 的 IHDR，返回真实像素宽高（不是请求宽度）。"""
    try:
        with open(path, "rb") as fh:
            head = fh.read(24)
        if head[:8] == b"\x89PNG\r\n\x1a\n" and head[12:16] == b"IHDR":
            return (int.from_bytes(head[16:20], "big"),
                    int.from_bytes(head[20:24], "big"))
    except Exception:  # noqa: BLE001
        pass
    return (None, None)


def download(url, dest, retries=3):
    delay = 5.0
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as resp:
                blob = resp.read()
            if not blob:
                raise RuntimeError("空响应")
            with open(dest, "wb") as fh:
                fh.write(blob)
            return len(blob)
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 503, 502, 504):
                print("      [下载限流 %d] %ds 后重试…" % (exc.code, int(delay)),
                      file=sys.stderr, flush=True)
                time.sleep(delay)
                delay = min(delay * 2, 90)
            else:
                raise
        except Exception as exc:  # noqa: BLE001
            print("      [下载重试 %d/%d] %s" % (attempt + 1, retries, exc),
                  file=sys.stderr, flush=True)
            time.sleep(min(2.0 * (attempt + 1), 30))
    raise RuntimeError("下载失败 %s" % url)


def enumerate_all(reuse=False):
    """增量枚举：缓存里已有的前缀直接复用，只对新加的前缀发请求。

    （扩充字表时不重复请求旧字，也就不会把本机 IP 再次打进 Commons 的限流窗口。）
    """
    cached = {}
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8") as fh:
            cached = json.load(fh)
        print("[缓存] 已有 %d 个前缀的枚举结果" % len(cached), flush=True)
    if reuse:
        return cached

    enum = dict(cached)
    todo = [(char, prefix) for char, prefixes in TARGETS.items()
            for prefix in prefixes
            if "%s|%s" % (char, prefix) not in cached]
    if not todo:
        print("[缓存] 全部命中，无需请求 Commons API", flush=True)
        return enum
    print("[枚举] 需新查 %d 个前缀" % len(todo), flush=True)

    for char, prefix in todo:
        try:
            names = [n for n in list_files_for_prefix(prefix + "-")
                     if n.lower().endswith((".svg", ".png", ".jpg", ".jpeg"))]
        except Exception as exc:  # noqa: BLE001
            print("[WARN] 枚举失败 %s: %s" % (prefix, exc), file=sys.stderr)
            names = []
        enum["%s|%s" % (char, prefix)] = names
        acc = [n for n in names if parse_suffix(n, prefix)
               and parse_suffix(n, prefix)[0] in STAGE_INFO]
        print("[枚举] %s（前缀 %s-）-> %d 个文件，其中字形阶段 %d 个"
              % (char, prefix, len(names), len(acc)), flush=True)
        time.sleep(0.5)

    os.makedirs(DATA_DIR, exist_ok=True)
    with open(CACHE, "w", encoding="utf-8") as fh:
        json.dump(enum, fh, ensure_ascii=False, indent=2)
    return enum


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-download", action="store_true")
    ap.add_argument("--reuse", action="store_true",
                    help="复用 docs/data/acc_enumeration.json")
    args = ap.parse_args()

    os.makedirs(GLYPH_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    enum = enumerate_all(reuse=args.reuse)

    wanted = {}   # 纯文件名 -> (目标字, 前缀字, stage_key, variant)
    inventory = {}
    for char in TARGET_CHARS:
        rows = []
        for prefix in TARGETS[char]:
            names = enum.get("%s|%s" % (char, prefix), [])
            for name in names:
                parsed = parse_suffix(name, prefix)
                if not parsed:
                    continue
                key, variant = parsed
                if key not in STAGE_INFO:
                    continue
                rows.append({"file": name, "prefix": prefix,
                             "stage_key": key, "variant": variant or "1"})
                wanted[name] = (char, prefix, key, variant)
        inventory[char] = rows

    print("\n[信息] 共 %d 个采用文件，查询元数据…" % len(wanted), flush=True)
    infos = imageinfo(list(wanted.keys())) if wanted else {}

    manifest = {
        "source": "Wikimedia Commons — Ancient Chinese Characters (ACC)",
        "source_url": "https://commons.wikimedia.org/wiki/"
                      "Commons:Ancient_Chinese_characters",
        "generated_by": "scripts/collect_commons_glyphs.py",
        "tracing_not_artifact": True,
        "trace_source": TRACE_SOURCE,
        "warning": ("ACC 图像是依《說文解字》《六書通》《金文编》《續甲骨文编》"
                    "重绘的摹写，不是具体文物；不得标注为甲骨片号或青铜器名。"),
        "chars": TARGET_CHARS,
        "records": [],
    }
    raw = {}
    by_char = {}
    downloaded = 0
    already = 0

    for name in sorted(wanted):
        char, prefix, key, variant = wanted[name]
        info = infos.get("File:" + name)
        if not info:
            print("[WARN] 无 imageinfo: %s" % name, file=sys.stderr, flush=True)
            continue
        meta = info.get("extmetadata", {})
        credit = plain(meta.get("Credit", {}).get("value", ""))
        perm = plain(meta.get("Permission", {}).get("value", ""))
        licence = plain(meta.get("LicenseShortName", {}).get("value", ""))
        usage = plain(meta.get("UsageTerms", {}).get("value", ""))
        attr_req = meta.get("AttributionRequired", {}).get("value", "")
        desc = plain(meta.get("ImageDescription", {}).get("value", ""))
        cats = plain(meta.get("Categories", {}).get("value", ""))

        stage_cn, era, order = STAGE_INFO[key]
        url = info["url"].split("?")[0]
        dest_dir = os.path.join(GLYPH_DIR, key)
        os.makedirs(dest_dir, exist_ok=True)
        stem = name.rsplit(".", 1)[0]
        quoted_name = urllib.parse.quote(name)
        # upload.wikimedia.org 的原图直链对本机 IP 长期返回 429（原文
        # "Too many requests ... instead use thumbnail images in sizes listed
        #  on https://w.wiki/GHai"，Retry-After 600），而按需渲染的缩略图
        # 服务 thumb.wikimedia.org 正常 200。因此本地一律保存位图缩略图，
        # 原图直链仍完整记录在 direct_url 中备查。
        # 位图原图（多为 300×300 的楷书 PNG）不能请求 ≥ 原宽的缩略图，
        # 否则 MediaWiki 直接回落原图并触发 429，故按原宽下取一档。
        mime = info.get("mime", "")
        widths = []
        if "svg" in mime:
            widths.append(THUMB_WIDTH)
        else:
            ow = info.get("width") or 0
            if ow:
                widths.append(max(120, ow - 50))
        for w in WIDTH_LADDER:
            if w not in widths:
                widths.append(w)
        dest = os.path.join(dest_dir, "%s-thumb.png" % stem)
        rel = os.path.relpath(dest, ROOT).replace("\\", "/")
        thumb_url = THUMB_ENDPOINT + quoted_name + "?width=%d" % widths[0]

        file_size = None
        if os.path.exists(dest):
            already += 1
            file_size = os.path.getsize(dest)
        elif args.no_download:
            pass
        else:
            ok = False
            for w in widths:
                cand = THUMB_ENDPOINT + quoted_name + "?width=%d" % w
                try:
                    file_size = download(cand, dest)
                except Exception as exc:  # noqa: BLE001
                    print("[WARN] 下载失败 w=%d %s: %s" % (w, name, exc),
                          file=sys.stderr, flush=True)
                    continue
                thumb_url = cand
                downloaded += 1
                ok = True
                time.sleep(0.6)
                break
            if not ok:
                continue
        px = png_size(dest) if os.path.exists(dest) else (None, None)

        rec = {
            "char": char,
            "search_prefix": prefix,
            "form": "繁" if prefix != char else "简",
            "stage_key": key,
            "stage": stage_cn,
            "era": era,
            "timeline_order": order,
            "variant": variant or "1",
            "commons_title": "File:" + name,
            "local_file": rel if os.path.exists(dest) else None,
            "file_bytes": file_size,
            "direct_url": url,
            "thumb_url": thumb_url,
            "local_pixel_width": px[0],
            "local_pixel_height": px[1],
            "special_filepath": ("https://commons.wikimedia.org/wiki/"
                                 "Special:FilePath/" + urllib.parse.quote(name)),
            "description_url": "https://commons.wikimedia.org/wiki/" +
                               urllib.parse.quote(("File:" + name).replace(" ", "_")),
            "mime": info.get("mime", ""),
            "width": info.get("width"),
            "height": info.get("height"),
            "license": licence,
            "usage_terms": usage,
            "attribution_required": attr_req,
            "credit_text": credit,
            "permission_text": perm[:600],
            "tracing_not_artifact": True,
            "artifact_catalogues_in_metadata": extract_catalogues(credit, perm, desc),
            "note": ("此图不得标注为具体文物；若 metadata 里出现著录号，"
                     "只是分类/命名残留，不构成出处。"),
            "categories": cats,
        }
        manifest["records"].append(rec)
        by_char.setdefault(char, []).append(
            "%s%s" % (key, "-" + variant if variant else ""))
        raw["File:" + name] = info

    with open(os.path.join(DATA_DIR, "commons_glyphs.json"), "w",
              encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(DATA_DIR, "commons_inventory.json"), "w",
              encoding="utf-8") as fh:
        json.dump(inventory, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(DATA_DIR, "commons_files_raw.json"), "w",
              encoding="utf-8") as fh:
        json.dump(raw, fh, ensure_ascii=False, indent=2)

    print("\n[完成] 落盘 %d 条记录（本次新下载 %d，已有 %d）"
          % (len(manifest["records"]), downloaded, already))
    print("\n[每字覆盖]")
    for char in TARGET_CHARS:
        print("  %s : %s" % (char, ", ".join(sorted(set(by_char.get(char, []))))
                             or "（无）"))
    missing = [c for c in TARGET_CHARS if not by_char.get(c)]
    print("\n[完全无图] %s" % ("、".join(missing) if missing else "（无）"))
    if set(by_char) and "clerical" not in {
            r["stage_key"] for r in manifest["records"]}:
        print("[警告] 全系列没有隶书字形图，时间轴隶书段需另找来源。")


if __name__ == "__main__":
    main()
