# -*- coding: utf-8 -*-
"""扩充「实物对照」的图片，并执行「只保留能看见铭文/字的图」这条规则。

规则（2026-11 用户拍板，方案 A）：
  1. 只保留图上能看见文字（铭文拓片、拓本、碑面刻字）的图；
     器物全景照、展厅照一律不要 —— 那类图上看不到任何字形。
  2. 拿不到铭文图的实物，不显示图片，只保留文字著录。
  3. PDF 拓本轴允许纳入：取页面上面积最大的内嵌图，缩到 900px 宽。
  4. 甲骨、简牍，以及其余期，若没有可确认的铭文图，就不配图。

做法：
  · 先按规则清洗现有 27 张（保留铭文类、删掉器物全景照）；
  · 再从 evidence_chain.json 里被引用过的器物/碑刻中取目标清单，
    逐个在 Wikimedia Commons 检索「铭文类」候选并下载；
  · 结果写回 docs/data/artifacts.json（含 shows_text / image_kind / 说明）。

用法：
  python scripts/expand_artifacts.py --dry-run          # 只看会做什么，不动文件
  python scripts/expand_artifacts.py --max 40           # 只处理前 40 个目标（分批跑）
  python scripts/expand_artifacts.py                    # 全量
"""
import argparse
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAIN = os.path.join(ROOT, "docs", "data", "evidence_chain.json")
MANIFEST = os.path.join(ROOT, "docs", "data", "artifacts.json")
OUTDIR = os.path.join(ROOT, "docs", "artifacts")

API = "https://commons.wikimedia.org/w/api.php"
THUMB = "https://commons.wikimedia.org/wiki/Special:FilePath/"
UA = "hanzi-glyph-timeline/1.0 (research; educational use)"
WIDTH = 900

# ---------------------------------------------------------------- 分类关键词
# 图上确实有文字：拓片、拓本、铭文、刻辞、石经、碑面
RE_TEXT = re.compile(
    r"(inscription|rubbings?|拓本|拓片|墨拓|全形拓|铭文|銘文|金文|刻辞|刻辭|"
    r"石经|石經|碑文|碑面|stele text|classics? on stone)", re.I)
# 明显是器物本体/展厅：标题含这些且不含 RE_TEXT 时，基本看不到字
RE_OBJECT = re.compile(r"(museum|博物馆|博物館|collection|bronze|鼎|簋|盤|盘|卣|壺|壶|尊|器|展)",
                       re.I)
RE_TEXT_EXT = re.compile(r"\.(jpe?g|png|tiff?|pdf)$", re.I)
# 展厅/博物馆展陈照（文字通常看不清）
RE_EXHIBIT = re.compile(r"(museum|gallery|展厅|展廳|博物院|exhibition)", re.I)
OK_MIME = {"image/jpeg", "image/png", "image/tiff", "application/pdf"}

# 已确认「图上就是铭文」的例外（标题不带关键词，但内容确实是文字）
ALLOW = {
    "File:错金“鄂君启”青铜节03699.jpg",
}

# 被引用过的碑刻（从 evidence 里提取；这里显式列出以便附英文检索词）
STELES = {
    "开成石经": ["开成石经", "Kaicheng Stone Classics", "開成石經"],
    "熹平石经": ["熹平石经", "Xiping Stone Classics", "熹平石經"],
    "三体石经": ["三体石经", "Zhengshi Stone Book", "三體石經"],
    "多宝塔碑": ["多宝塔碑", "Duobao Pagoda Stele"],
    "九成宫醴泉铭": ["九成宫醴泉铭", "Jiucheng Palace", "九成宮醴泉銘"],
    "玄秘塔碑": ["玄秘塔碑", "Xuanmi Pagoda Stele", "Xuan mi ta bei"],
    "礼器碑": ["礼器碑", "Li Qi bei", "禮器碑"],
    "史晨碑": ["史晨碑", "Shi Chen bei"],
    "张迁碑": ["张迁碑", "Zhang Qian bei", "張遷碑"],
    "衡方碑": ["衡方碑", "Hengfang bei"],
    "颜勤礼碑": ["颜勤礼碑", "Yan Qinli Stele", "顏勤禮碑"],
    "雁塔圣教序": ["雁塔圣教序", "Yanta Shengjiao Xu", "大慈恩寺三藏圣教序"],
}
STELES_ZHS = {k: v[0] for k, v in STELES.items()}
STELES_ALT = {k: v for k, v in STELES.items()}

# 名器的英文检索词（Commons 上拉丁化标题命中率更高）
EN = {
    "大盂鼎": "Da Yu ding", "毛公鼎": "Mao Gong ding", "散氏盤": "San Shi pan",
    "大克鼎": "Da Ke ding", "利簋": "Li gui", "史墻盤": "Shi Qiang pan",
    "曶鼎": "Hu ding", "多友鼎": "Duo You ding", "令鼎": "Ling ding",
    "頌鼎": "Song ding", "靜卣": "Jing you", "保卣": "Bao you",
    "天亡簋": "Tian Wang gui", "九年衛鼎": "Wei ding", "虢季子白盤": "Guo Ji Zi Bai pan",
    "司母戊方鼎": "Simuwu ding", "大禾方鼎": "Dahe fangding", "中山王方壺": "Zhongshan",
    "鄂君啟舟節": "E Jun Qi", "同簋": "Tong gui", "班簋": "Ban gui",
    "小臣傳簋": "Xiaochen Chuan gui", "大簋": "Da gui", "卯簋": "Mao gui",
}

VESSEL_CH = "鼎|簋|盤|盘|卣|壺|壶|鐘|钟|節|节|尊|鬲|盨|盉|匜|豆|鑑|鉴|鐃|铙|戈|劍|剑|簠|觥|觶|觚|爵|斝|缶|爐|炉|盂|彝|匏"
RE_PAIR = re.compile(r"([\u4e00-\u9fff]{1,7}(?:%s))[^；;。\n]{0,6}?集成\s*(\d{3,5})" % VESSEL_CH)


def api(params, tries=5, pace=0.6):
    p = {"format": "json", "formatversion": "2"}
    p.update(params)
    url = API + "?" + urllib.parse.urlencode(p)
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                time.sleep(pace)
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 503, 502, 504):
                time.sleep(3 * (2 ** i))
                continue
            raise
        except Exception as e:                                   # noqa: BLE001
            last = e
            time.sleep(2 * (2 ** i))
    raise RuntimeError("Commons API 失败：%s" % last)


def search_files(q, n=12):
    d = api({"action": "query", "list": "search", "srsearch": q,
             "srnamespace": "6", "srlimit": str(n)})
    return [x["title"] for x in d.get("query", {}).get("search", [])]


def imageinfo(titles):
    out = {}
    for i in range(0, len(titles), 25):
        chunk = titles[i:i + 25]
        d = api({"action": "query", "titles": "|".join(chunk), "prop": "imageinfo",
                 "iiprop": "url|size|mime|extmetadata"})
        for pg in d.get("query", {}).get("pages", []):
            info = (pg.get("imageinfo") or [{}])[0]
            if not info:
                continue
            md = info.get("extmetadata") or {}
            out[pg["title"]] = {
                "url": (info.get("url") or "").split("?")[0],
                "width": info.get("width") or 0,
                "height": info.get("height") or 0,
                "mime": info.get("mime") or "",
                "license": (md.get("LicenseShortName") or {}).get("value", ""),
                "license_url": (md.get("LicenseUrl") or {}).get("value", ""),
                "credit": re.sub(r"<[^>]+>", "", (md.get("Artist") or {}).get("value", ""))[:120],
                "desc": (md.get("ImageDescription") or {}).get("value", ""),
            }
    return out


def score(title, info, name, is_stele):
    s = 0
    t = title.lower()
    if RE_TEXT.search(title):
        s += 40
    if re.search(r"拓本|拓片|墨拓|全幅|轴|軸", title):
        s += 15
    if is_stele:
        s += 20                                   # 碑面本身就有字
    if info["mime"] == "application/pdf":
        s -= 8                                    # 要转换，略降权
    lic = (info.get("license") or "").lower()
    if "public domain" in lic or "pd" == lic.strip():
        s += 18
    elif "cc0" in lic:
        s += 16
    elif "cc by" in lic:
        s += 8
    if info["width"] >= 1200:
        s += 10
    if name in title:
        s += 6
    if RE_OBJECT.search(title) and not RE_TEXT.search(title):
        s -= 25                                   # 器物全景照，看不到字
    return s


def fetch(url, timeout=180):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read(), r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            if e.code in (429, 503):
                time.sleep(6 * (2 ** i))
                continue
            raise
        except Exception:                                        # noqa: BLE001
            time.sleep(4 * (2 ** i))
    return None, ""


# ---------------------------------------------------------------- PDF 转图
def pdf_to_image(raw, width=WIDTH):
    from pypdf import PdfReader
    from PIL import Image
    tmp = os.path.join(os.environ.get("TEMP", "."), "_dsh_expand.pdf")
    with open(tmp, "wb") as fh:
        fh.write(raw)
    try:
        rd = PdfReader(tmp)
        best, area = None, 0
        for page in rd.pages[:2]:
            try:
                imgs = list(page.images)
            except Exception:                                    # noqa: BLE001
                imgs = []
            for im in imgs:
                try:
                    img = Image.open(io.BytesIO(im.data))
                    img.load()
                except Exception:                                # noqa: BLE001
                    continue
                if img.width * img.height > area:
                    best, area = img, img.width * img.height
        return best
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def save_image(raw, ctype, dest_base):
    """落盘；PDF 转图并统一缩到 WIDTH。返回 (路径, 宽, 高, 后缀)。"""
    from PIL import Image
    if "pdf" in ctype:
        img = pdf_to_image(raw)
        if img is None:
            return None
    else:
        try:
            img = Image.open(io.BytesIO(raw))
            img.load()
        except Exception:                                        # noqa: BLE001
            return None
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    if img.width > WIDTH:
        h = max(1, round(img.height * WIDTH / img.width))
        img = img.resize((WIDTH, h), Image.LANCZOS)
    # 照片类扫描件用 JPEG 省体积，线稿/透明图用 PNG
    ext = ".png" if ("pdf" in ctype and img.mode == "L") else ".jpg"
    path = dest_base + ext
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if ext == ".jpg":
        img.convert("RGB").save(path, "JPEG", quality=86, optimize=True)
    else:
        img.save(path, "PNG", optimize=True)
    return path, img.width, img.height, ext


# ---------------------------------------------------------------- 目标清单
def build_targets():
    chain = json.load(open(CHAIN, encoding="utf-8"))
    cov = {}
    for c in chain["chars"]:
        for st in c["stages"]:
            for ev in st.get("evidence", []):
                cit = ev.get("citation") or ""
                if not cit or cit == "无":
                    continue
                for nm, no in RE_PAIR.findall(cit):
                    d = cov.setdefault(nm.strip(), {"integrated_no": no, "chars": set()})
                    d["chars"].add(c["char"])
                if ev.get("type") in ("青铜器名+集成号",) and not RE_PAIR.findall(cit):
                    for nm in re.findall(r"([\u4e00-\u9fff]{2,6}(?:%s))" % VESSEL_CH, cit):
                        cov.setdefault(nm, {"integrated_no": "", "chars": set()})["chars"].add(c["char"])
    bronzes = [{"kind": "bronze", "id": nm, "names": [nm],
                "integrated_no": v["integrated_no"], "chars": sorted(v["chars"])}
               for nm, v in cov.items()]
    bronzes.sort(key=lambda x: (-len(x["chars"]), x["id"]))
    steles = [{"kind": "stele", "id": nm, "names": [nm],
               "integrated_no": "", "chars": []} for nm in STELES]
    return bronzes, steles


def norm_kind(is_stele, title):
    """统一图类标签：
    rubbing=拓片（文字）/ stele=碑面刻字（石面照片）/ inscribed_object=器上铭文（原器照片）
    photo=整器照（看不到字，不收）
    """
    t = title or ""
    if t in ALLOW:
        return "inscribed_object"        # 人工确认「字就在器物上」的原器照
    if RE_TEXT.search(t):
        return "rubbing"
    return "stele" if is_stele else "photo"


def looks_like_copy(title, name):
    """后人临本/节临/摹本 —— 字能看见，但不是这件器物/碑本身，不能当实物图。"""
    t = title or ""
    if RE_TEXT.search(t):
        return False                     # 真拓片里不会有「临/摹」
    if re.search(r"[临臨摹仿]", t):
        return True
    if re.search(r"[节節]", t) and name and name in t:
        return True
    return False


def stem_key(title):
    """去掉括号补充与标点，用来识别「同一张图的裁剪版」。"""
    t = re.sub(r"\([^)]*\)", "", title or "")
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]", "", t.lower())


def clean_existing(art, dry=False):
    """按新规则清洗现有图片：只留铭文/碑面类。返回 (保留, 删除)。"""
    keep, drop = [], []
    for a in art.get("artifacts", []):
        is_stele = a.get("kind") == "stele"
        nm = (a.get("names") or [""])[0]
        seen = {}
        for im in a.get("images", []):
            t = im.get("commons_title", "")
            if is_stele:
                # 碑：拓片或碑面照片都算「看得见字」；展厅照与后人临本不算
                ok = (bool(RE_TEXT.search(t))
                      or (not RE_EXHIBIT.search(t) and not looks_like_copy(t, nm)))
            else:
                # 青铜器：只有拓片/铭文类才收，整器照一律不收
                ok = t in ALLOW or bool(RE_TEXT.search(t))
            if ok:
                # 同一张图的裁剪版只留一张（保留像素面积大的）
                sk = stem_key(t)
                prev = seen.get(sk)
                if prev is not None:
                    area = (im.get("width") or 0) * (im.get("height") or 0)
                    parea = (prev.get("width") or 0) * (prev.get("height") or 0)
                    if area > parea:
                        seen[sk] = im
                        drop.append((a, prev))
                    else:
                        drop.append((a, im))
                    continue
                seen[sk] = im
                im["image_kind"] = norm_kind(is_stele, t)
                keep.append((a, im))
            else:
                drop.append((a, im))
    return keep, drop


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--clean-only", action="store_true",
                    help="只按当前规则清洗现有清单（不联网检索）")
    ap.add_argument("--max", type=int, default=0, help="最多处理多少个新目标")
    args = ap.parse_args()

    art = json.load(open(MANIFEST, encoding="utf-8"))
    keep, drop = clean_existing(art)
    print("== 清洗现有图 ==")
    print("  保留 %d 张，删除 %d 张（器物全景照/展厅照）" % (len(keep), len(drop)))
    for a, im in drop:
        print("    - %s：%s" % (a["names"][0], im["commons_title"][:64]))
    if not args.dry_run:
        for a, im in drop:
            p = os.path.join(ROOT, im["file"])
            if os.path.exists(p):
                os.remove(p)

    have = {a["id"] for a, _ in keep}
    have_names = set()
    for a, _im in keep:
        for n in (a.get("names") or []):
            have_names.add(n)
    bronzes, steles = build_targets()
    targets = [t for t in bronzes] + steles
    # 注意：旧清单的 id 是英文 slug（da-yu-ding），新目标是中文名（大盂鼎），
    # 所以必须再按「中文名」去重，否则同一件器物会被采两遍。
    todo = [t for t in targets
            if t["id"] not in have and not (set(t["names"]) & have_names)]
    print("\n== 目标 ==")
    print("  被引用的青铜器 %d 个、碑刻 %d 个；已有图 %d 个；待采 %d 个"
          % (len(bronzes), len(steles), len(have), len(todo)))
    if args.max:
        todo = todo[:args.max]
        print("  （本次只处理前 %d 个）" % len(todo))

    used = {im["commons_title"] for _, im in keep}
    results = {}

    def build_out():
        by_id = {}
        for a, im in keep:
            by_id.setdefault(a["id"], {"id": a["id"], "kind": a["kind"], "names": a.get("names", []),
                                       "museum": a.get("museum", ""),
                                       "integrated_no": a.get("integrated_no", ""), "images": []})
            by_id[a["id"]]["images"].append(im)
        for k, v in results.items():
            if k in by_id:
                by_id[k]["images"] += v["images"]
            else:
                by_id[k] = v
        arts = [v for v in by_id.values() if v["images"]]
        have_nm = set()
        for a in arts:
            for n in (a.get("names") or []):
                have_nm.add(n)
        # 用「中文名」判断未找到：旧条目 id 是英文 slug，不能直接比 id
        not_found = [{"id": t["id"], "names": t["names"], "kind": t["kind"]}
                     for t in targets if not (set(t["names"]) & have_nm)]
        imgs = [im for a in arts for im in a["images"]]
        out = {
            "generated_by": "scripts/expand_artifacts.py",
            "source": "Wikimedia Commons（铭文拓片/拓本/碑面刻字）",
            "note": "只收录图面上能看见文字（铭文、拓片、碑面）的图片；器物全景照与展厅照不收。"
                    "每张图的文字属于该器/碑的铭文，本字见于该铭文，但图上未标出具体位置。",
            "rule": "shows_text=true 才收录",
            "width_requested": WIDTH,
            "count": {"artifacts": len(arts), "images": len(imgs), "not_found": len(not_found)},
            "images": imgs,
            "artifacts": arts,
            "not_found": not_found,
        }
        return out, arts, imgs, not_found

    def flush():
        """增量写盘 —— 采到一件就落一件，中断后可原地续跑。"""
        out, arts, imgs, not_found = build_out()
        os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
        json.dump(out, open(MANIFEST, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        return out, arts, imgs, not_found

    if args.clean_only:
        out, arts, imgs, not_found = flush()
        print("\n[clean-only] %s → %d 个实物 / %d 张图 / 未找到 %d 件"
              % (MANIFEST, len(arts), len(imgs), len(not_found)))
        return

    for idx, t in enumerate(todo, 1):
        nm = t["names"][0]
        is_stele = t["kind"] == "stele"
        qs = []
        if is_stele:
            qs += STELES[nm][:2]
        else:
            qs.append(nm)
            if nm in EN:
                qs.append(EN[nm])
            qs.append(nm + " 铭文")
        cand = []
        for q in qs:
            try:
                cand += [x for x in search_files(q) if x not in cand]
            except Exception as e:                               # noqa: BLE001
                print("  !! %s 检索失败：%s" % (q, e))
        if not cand:
            print("  [%2d/%d] %-12s → 无候选" % (idx, len(todo), nm))
            continue
        # 先按标题筛（名字 + 允许的扩展名），只对幸存者查 imageinfo —— 省掉大量接口调用
        alias = EN.get(t["id"], "")
        pre = []
        for title in cand:
            if not RE_TEXT_EXT.search(title) or title in used:
                continue
            if not any(n in title for n in t["names"]) and not (alias and alias.lower() in title.lower()):
                continue
            # 硬闸门：青铜器必须标题里就有「拓片/铭文/…」这类字样，否则一律不要
            # （只靠「公有领域 + 尺寸」打分会让「中山王方壺」抓到一张城市河流照）。
            if is_stele:
                if RE_EXHIBIT.search(title) and not RE_TEXT.search(title):
                    continue
                if looks_like_copy(title, nm):
                    continue
            else:
                if title not in ALLOW and not RE_TEXT.search(title):
                    continue
            pre.append(title)
        infos = imageinfo(pre) if pre else {}
        scored = []
        for title, info in infos.items():
            if info["mime"] not in OK_MIME:
                continue
            sc = score(title, info, nm, is_stele)
            if sc < 40:
                continue
            scored.append((sc, title, info))
        scored.sort(key=lambda x: -x[0])
        if not scored:
            print("  [%2d/%d] %-12s → 候选 %d 个，名字对得上的 %d 个，但没有『看得出字』的"
                  % (idx, len(todo), nm, len(cand), len(pre)))
            continue
        picked = []
        seen_stem = set()
        for sc, title, info in scored[:3]:
            if len(picked) >= 2:
                break
            if any(RE_TEXT.search(p[1]) for p in picked) and not RE_TEXT.search(title):
                continue
            sk = stem_key(title)
            if sk in seen_stem:            # 同一张图的裁剪版，不留两份
                continue
            seen_stem.add(sk)
            picked.append((sc, title, info))
        got = []
        for n, (sc, title, info) in enumerate(picked, 1):
            fn = "%s-%d" % (t["id"], n)
            base = os.path.join(OUTDIR, t["kind"], fn)
            if args.dry_run:
                print("  [%2d/%d] %-12s → 将下载 %s (score %d)" % (idx, len(todo), nm, title[:56], sc))
                continue
            q = THUMB + urllib.parse.quote(title.replace("File:", "")) + "?width=%d" % WIDTH
            raw, ctype = fetch(q)
            if not raw:
                print("    × 下载失败 %s" % title[:56])
                continue
            saved = save_image(raw, ctype, base)
            if not saved:
                print("    × 解码失败 %s" % title[:56])
                continue
            path, w, h, ext = saved
            rel = os.path.relpath(path, ROOT).replace("\\", "/")
            got.append({
                "file": rel, "bytes": os.path.getsize(path),
                "image_kind": "stele" if is_stele else "rubbing",
                "shows_text": True,
                "credit": info["credit"], "license": info["license"],
                "license_url": info["license_url"], "commons_title": title,
                "description_url": "https://commons.wikimedia.org/wiki/" +
                                   urllib.parse.quote(title.replace(" ", "_")),
                "width": w, "height": h,
                "source_mime": info["mime"],
            })
            used.add(title)
        if got:
            results[t["id"]] = {"id": t["id"], "kind": t["kind"], "names": t["names"],
                                "museum": t.get("museum", ""),
                                "integrated_no": t["integrated_no"], "images": got}
            print("  [%2d/%d] %-12s → 取 %d 张：%s"
                  % (idx, len(todo), nm, len(got), " | ".join(g["commons_title"][:40] for g in got)))
            if not args.dry_run:
                flush()          # 采到一件就落盘，中途被打断也不丢进度
        time.sleep(0.4)

    out, arts, imgs, not_found = build_out() if args.dry_run else flush()
    if args.dry_run:
        print("\n[dry-run] 未改动任何文件；预计 %d 个实物 / %d 张图" % (len(arts), len(imgs)))
        return
    print("\n[写出] %s → %d 个实物 / %d 张图 / 未找到 %d 件"
          % (MANIFEST, len(arts), len(imgs), len(not_found)))
    print("[未找到] " + "、".join(x["names"][0] for x in not_found[:40]))


if __name__ == "__main__":
    main()
