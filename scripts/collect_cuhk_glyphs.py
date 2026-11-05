# -*- coding: utf-8 -*-
"""抓 CUHK《漢語多功能字庫》的「逐字字形图」——每个字、每件实物，只有这一个字。

为什么用它：Wikimedia Commons 上能免费拿到的是整器/整碑照片（一件东西几百上千字），
读者在图上根本找不到目标字。CUHK 字库把每个字从原拓/简牍上切下来，一张图就是这个字
本身，并附出处（器名＋集成号／简牍篇名＋简号／甲骨合集号）。

代价（已在方案里说明并由用户拍板接受）：
  * 图只有 75x75（试过 size=big / big=1 / w=300，返回字节数不变）；
  * 站方页脚为「© 版權所有」，无再分发许可，只能作学习引用，交付物必须注明来源。

用法：
  python scripts/collect_cuhk_glyphs.py              # 跑默认字表
  python scripts/collect_cuhk_glyphs.py --dry-run    # 只解析不下载
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_cuhk_glyphs import parse                            # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://humanum.arts.cuhk.edu.hk/Lexis/lexi-mf/"
OUT_DIR = os.path.join(ROOT, "docs", "cuhk_glyphs")
MANIFEST = os.path.join(ROOT, "docs", "data", "cuhk_glyphs.json")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

# 字头：默认从 docs/data/chain/index.json 读全部 53 字＋它们的繁体/异体字头
VARIANT_OF = {"學": "学", "從": "从", "雲": "云", "華": "花", "艸": "草",
              "風": "风", "馬": "马", "車": "车", "門": "门"}
FALLBACK = ["金", "木", "水", "火", "土", "雷", "云", "人", "从", "草", "花", "孝", "学",
            "學", "從", "雲", "華", "艸"]


def load_chars():
    idx_path = os.path.join(ROOT, "docs", "data", "chain", "index.json")
    try:
        doc = json.load(open(idx_path, encoding="utf-8"))
    except Exception:                                        # noqa: BLE001
        return list(FALLBACK)
    out = []
    for it in doc.get("chars", []):
        c = it["char"]
        if c not in out:
            out.append(c)
        for v in (it.get("variants") or []):
            if v and v not in out:
                out.append(v)
    return out

EXT_BY_TYPE = {"image/jpeg": ".jpg", "image/png": ".png", "image/gif": ".gif"}


def get(url, referer=None, timeout=45, retries=5):
    last = None
    for i in range(retries):
        req = urllib.request.Request(url)
        req.add_header("User-Agent", UA)
        req.add_header("Accept-Language", "zh-CN,zh;q=0.9")
        if referer:
            req.add_header("Referer", referer)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read(), r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410):
                raise
            last = e
        except Exception as e:                                # noqa: BLE001
            last = e
        time.sleep(0.6 * (i + 1))
    raise last if last else RuntimeError("failed")


def fetch_page(ch):
    url = BASE + "search.php?word=" + urllib.parse.quote(ch)
    body, _ = get(url)
    return url, body.decode("utf-8", "replace")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--chars", nargs="*", default=None)
    args = ap.parse_args()
    chars = args.chars or load_chars()
    print("[字头] %d 个：%s" % (len(chars), "".join(chars)))

    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)

    records = []
    for ch in chars:
        try:
            page_url, html_text = fetch_page(ch)
        except Exception as e:                                # noqa: BLE001
            print("[跳过] %s 页面抓取失败：%s" % (ch, e))
            continue
        rows = parse(html_text)
        print("[%s] 解析到 %d 张逐字字形图" % (ch, len(rows)))
        for idx, r in enumerate(rows):
            full = urllib.parse.urljoin(page_url, r["src"])
            ext = ".jpg"
            local = None
            if not args.dry_run:
                dest_dir = os.path.join(OUT_DIR, r["stage"])
                os.makedirs(dest_dir, exist_ok=True)
                name = "%s-%02d%s" % (ch, idx, ext)
                dest = os.path.join(dest_dir, name)
                if not os.path.exists(dest):
                    try:
                        blob, ctype = get(full, referer=page_url)
                        if len(blob) < 200:
                            print("   [空图] %s" % r["src"][:60])
                            continue
                        ext = EXT_BY_TYPE.get(ctype.split(";")[0].strip(), ".jpg")
                        if not dest.endswith(ext):
                            dest = dest[:-4] + ext
                        with open(dest, "wb") as fh:
                            fh.write(blob)
                    except Exception as e:                    # noqa: BLE001
                        print("   [下载失败] %s %s" % (r["src"][:50], e))
                        continue
                local = os.path.relpath(dest, ROOT).replace("\\", "/")
                if not os.path.exists(os.path.join(ROOT, local)):
                    continue
            records.append({
                "char": ch,
                "base": VARIANT_OF.get(ch, ch),
                "stage": r["stage"],
                "stage_cn": r["stage_cn"],
                "artifact": r["artifact"],
                "era": r["era"],
                "ref": r["ref"],
                "caption": r["tip"],
                "local_file": local,
                "bytes": os.path.getsize(os.path.join(ROOT, local)) if local else 0,
                "source_page": page_url,
                "source_image": full,
            })
        time.sleep(0.3)

    if args.dry_run:
        print("[dry-run] 共 %d 条记录，未写文件" % len(records))
        return

    doc = {
        "generated_by": "scripts/collect_cuhk_glyphs.py",
        "source": "香港中文大學《漢語多功能字庫》 https://humanum.arts.cuhk.edu.hk/Lexis/lexi-mf/",
        "license_note": ("站方页脚为「© 版權所有」，未给出再分发许可。此处仅按学习／研究引用保存 "
                         "75×75 的逐字字形图，每张都注明出自哪件器物／哪支简，"
                         "不作商业使用；权利人如有异议请告知，将立即移除。"),
        "pixel": "75x75（源站唯一提供的尺寸，试过 size=big/big=1/w=300 均不变）",
        "count": len(records),
        "records": records,
    }
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)

    by_stage = {}
    for r in records:
        by_stage[r["stage"]] = by_stage.get(r["stage"], 0) + 1
    print("[完成] %d 条 -> %s" % (len(records), MANIFEST))
    print("[分布] " + "  ".join("%s=%d" % (k, by_stage[k]) for k in sorted(by_stage)))
    total = sum(r["bytes"] for r in records)
    print("[体积] %.2f MB" % (total / 1048576.0))


if __name__ == "__main__":
    main()
