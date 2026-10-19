# -*- coding: utf-8 -*-
"""清洗第一轮 collect_artifacts.py 抓到的「实物对照」图片，并按原 schema 重写清单。

为什么要这一步：第一轮用的是宽松评分（拓片关键词 + 许可 + 尺寸），没有校验文件名里
是否真的出现这件器物/这通碑的名字，于是抓回了几张明显错配的图，例如
  · 散氏盤 抓成 "Coahuilla Indian family ..."（美洲原住民家庭合影）
  · 班簋   抓成一份越南文奏折扫描
  · 靜卣   抓成《西周 篆书毛公鼎全形拓轴》（那是毛公鼎）
  · 同簋蓋 抓成曾伯文簋
  · 張遷碑/衡方碑 抓成现代人的隶书节临作品（不是碑）
  · 開成石經/多寶塔碑 抓成 "Beilin Stone Museum" 展厅照

做法：对每件实物给出「标题必须命中」的正则（中文名 + 拉丁转写），外加全局拒收
（节临/节录/展厅照/无关扫描件），只保留能确认是这件实物的图；清不掉的把该件从
清单里移除并记进 not_found，同时删除盘上已下载的错误文件。另为開成石經补两张已核对的图。

输出字段与 collect_artifacts.py 完全一致（id/kind/names/museum/integrated_no/images，
图片内 file/bytes/image_kind/credit/license/license_url/commons_title/description_url/width/height）。

用法：python scripts/refine_artifacts.py [--dry-run]
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART_DIR = os.path.join(ROOT, "docs", "artifacts")
MANIFEST = os.path.join(ROOT, "docs", "data", "artifacts.json")

API = "https://commons.wikimedia.org/w/api.php"
UA = "hanzi-glyph-timeline/1.0 (research; educational use)"
THUMB = "https://commons.wikimedia.org/wiki/Special:FilePath/%s?width=900"

GLOBAL_REJECT = re.compile(
    r"隶书节|隸書節|节录|節錄|节临|節臨|临本|臨本|Beilin Stone Museum|Coahuilla|Bản tấu"
)

# id, kind, 规范名, 标题必须命中
ART = [
    ("da-yu-ding", "bronze", "大盂鼎", r"大盂鼎|大盂|Da Yu [Dd]ing"),
    ("mao-gong-ding", "bronze", "毛公鼎", r"毛公鼎|Mao Gong [Dd]ing"),
    ("san-shi-pan", "bronze", "散氏盤", r"散氏盤|散氏盘|散盤|散盘|San Shi pan|San shi pan"),
    ("da-ke-ding", "bronze", "大克鼎", r"大克鼎|Da Ke [Dd]ing|Ke Ding"),
    ("li-gui", "bronze", "利簋", r"利簋|Li [Gg]ui|Li\" Bronze"),
    ("shi-qiang-pan", "bronze", "史牆盤", r"史牆盤|史墙盘|牆盤|墙盘|Shi Qiang pan|Shi qiang pan"),
    ("hu-ding", "bronze", "曶鼎", r"曶鼎|曶"),
    ("ban-gui", "bronze", "班簋", r"班簋|班殷|Ban [Gg]ui"),
    ("duo-you-ding", "bronze", "多友鼎", r"多友鼎|多友|Duo You [Dd]ing"),
    ("e-jun-qi-jie", "bronze", "鄂君啟舟節", r"鄂君啟|鄂君启|E Jun Qi|E jun Qi|舟節|舟节"),
    ("jing-you", "bronze", "靜卣", r"靜卣|静卣|Jing you|Jing You"),
    ("wo-fang-ding", "bronze", "我方鼎", r"我方鼎|我鼎|Wo fang [Dd]ing"),
    ("shi-shou-ding", "bronze", "史獸鼎", r"史獸鼎|史兽鼎|師𤞷鼎|Shi shou [Dd]ing"),
    ("bao-you", "bronze", "保卣", r"保卣|Bao [Yy]ou"),
    ("tong-gui-gai", "bronze", "同簋蓋", r"同簋"),
    ("peng-sheng-gui", "bronze", "倗生簋", r"倗生簋|倗生|Pengsheng"),
    ("kai-cheng-shi-jing", "stele", "開成石經",
     r"開成石經|开成石经|Kaicheng|Kai cheng|Classiques sur pierre|Yijing stele"),
    ("xi-ping-shi-jing", "stele", "熹平石經", r"熹平石經|熹平石经|Xiping|Xi ping"),
    ("zhang-qian-bei", "stele", "張遷碑", r"張遷碑|张迁碑|Zhang Qian [Bb]ei"),
    ("li-qi-bei", "stele", "禮器碑", r"禮器碑|礼器碑|Li Qi [Bb]ei|Li qi [Bb]ei"),
    ("shi-chen-bei", "stele", "史晨碑", r"史晨碑|Shi Chen [Bb]ei"),
    ("heng-fang-bei", "stele", "衡方碑", r"衡方碑|Heng Fang [Bb]ei|Heng fang [Bb]ei"),
    ("jiu-cheng-gong", "stele", "九成宮醴泉銘", r"九成宮|九成宫|Jiu Cheng Gong|醴泉銘|醴泉铭"),
    ("duo-bao-ta-bei", "stele", "多寶塔碑", r"多寶塔|多宝塔|Duo Bao Ta|Duobao"),
    ("xuan-mi-ta-bei", "stele", "玄秘塔碑", r"玄秘塔|Xuan Mi Ta|Xuanmi"),
    ("yan-qin-li-bei", "stele", "顏勤禮碑", r"顏勤禮|颜勤礼|Yan Qin Li|Yan Qinli"),
    ("san-ti-shi-jing", "stele", "三體石經",
     r"三體石經|三体石经|San Ti Shi [Jj]ing|Zhengshi Stone|正始石經|正始石经"),
]

# 人工核对后补入：(Commons 标题, image_kind)
ADD = {
    "kai-cheng-shi-jing": [("Yijing stele Beilin.jpg", "photo"),
                           ("Classiques sur pierre.jpg", "photo")],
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
        except Exception as e:
            if i == tries - 1:
                print("    [放弃] %s" % e)
                return None
            time.sleep(5 * (2 ** i))
    return None


def imageinfo(titles):
    out = {}
    for i in range(0, len(titles), 40):
        chunk = titles[i:i + 40]
        d = api({"action": "query", "titles": "|".join("File:" + t for t in chunk),
                 "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata"})
        if not d or "query" not in d:
            continue
        for page in d["query"]["pages"].values():
            ii = (page.get("imageinfo") or [{}])[0]
            if not ii.get("url"):
                continue
            em = ii.get("extmetadata") or {}
            g = lambda k: re.sub(r"<[^>]+>", "", ((em.get(k) or {}).get("value") or "")).strip()
            out[page["title"].replace("File:", "")] = {
                "width": ii.get("width"), "height": ii.get("height"),
                "credit": g("Credit"), "license": g("LicenseShortName") or "?",
                "license_url": g("LicenseUrl"),
                "description_url": ii.get("descriptionurl", ""),
            }
        time.sleep(0.8)
    return out


def download(title, dest_noext):
    url = THUMB % urllib.parse.quote(title)
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
            if data[:8] == b"\x89PNG\r\n\x1a\n":
                ext = ".png"
            elif data[:2] == b"\xff\xd8":
                ext = ".jpg"
            else:
                ext = os.path.splitext(title)[1].lower() or ".jpg"
            path = dest_noext + ext
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(data)
            return path, len(data)
        except Exception as e:
            if i == 3:
                print("    [下载失败] %s: %s" % (title, e))
                return None, 0
            time.sleep(4 * (2 ** i))
    return None, 0


def main():
    dry = "--dry-run" in sys.argv
    if not os.path.exists(MANIFEST):
        print("找不到 %s，请先跑 collect_artifacts.py" % MANIFEST)
        return 1
    old = json.load(open(MANIFEST, encoding="utf-8"))
    by_id = {a["id"]: a for a in old.get("artifacts", [])}

    plan, drop_files, notes = [], [], []
    for aid, kind, name, pat in ART:
        rx = re.compile(pat, re.I)
        cur = by_id.get(aid, {}).get("images", [])
        keep = [im for im in cur
                if rx.search(im.get("commons_title", "")) and not GLOBAL_REJECT.search(im.get("commons_title", ""))]
        for im in cur:
            if im not in keep:
                drop_files.append(im["file"])
                notes.append("%s：删掉错配图 —— %s" % (name, im["commons_title"][:52]))
        plan.append((aid, kind, name, keep))

    n_add = sum(len(v) for v in ADD.values())
    print("保留 %d 件有图 / 删除 %d 个错配文件 / 新增 %d 张" % (
        sum(1 for _, _, _, k in plan if k), len(drop_files), n_add))
    for n in notes:
        print("  · " + n)
    if dry:
        print("[dry-run] 未改动任何文件")
        return 0

    for f in drop_files:
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            os.remove(p)
    print("[清理] 删除 %d 个错配文件" % len(drop_files))

    meta = imageinfo(sorted({t for v in ADD.values() for t, _ in v})) if n_add else {}

    out = {
        "generated_by": "scripts/refine_artifacts.py（在 collect_artifacts.py 之后做标题核对）",
        "source": old.get("source", "Wikimedia Commons"),
        "note": ("实物对照图：真正的文物原件照片或拓片，不是字形摹写。字形卡片里的"
                 "「本期著录」是文字证据（片号/器名+集成号/简号/碑名），两者不是一回事；"
                 "这些照片也不是摹写图的底本。"),
        "width_requested": old.get("width_requested", 900),
        "count": {"artifacts": 0, "images": 0, "not_found": 0},
        "images": [],
        "artifacts": [],
        "not_found": [],
    }

    for aid, kind, name, keep in plan:
        base = by_id.get(aid, {})
        item = {
            "id": aid, "kind": kind,
            "names": base.get("names") or [name],
            "museum": base.get("museum", ""),
            "integrated_no": base.get("integrated_no", ""),
            "images": list(keep),
        }
        for title, ik in ADD.get(aid, []):
            m = meta.get(title)
            if not m:
                print("  [缺] %s 取不到元数据：%s" % (name, title))
                continue
            stem = os.path.join(ART_DIR, kind, "%s-%d" % (aid, len(item["images"]) + 1))
            path, nb = download(title, stem)
            if not path:
                continue
            item["images"].append({
                "file": os.path.relpath(path, ROOT).replace(os.sep, "/"),
                "bytes": nb, "image_kind": ik,
                "credit": m["credit"], "license": m["license"],
                "license_url": m["license_url"],
                "commons_title": "File:" + title,
                "description_url": m["description_url"],
                "width": m["width"], "height": m["height"],
            })
            print("  + [%s] %s" % (name, title))
            time.sleep(0.6)

        if item["images"]:
            out["artifacts"].append(item)
        else:
            out["not_found"].append({"id": aid, "name": name,
                                     "reason": "本次在 Wikimedia Commons 未检索到可确认是该实物的照片或拓片"})
            print("  - [未找到] %s" % name)

    out["images"] = [im for a in out["artifacts"] for im in a["images"]]
    out["count"]["artifacts"] = len(out["artifacts"])
    out["count"]["images"] = len(out["images"])
    out["count"]["not_found"] = len(out["not_found"])

    with open(MANIFEST, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("[写出] %s → %d 个实物 / %d 张图 / 未找到 %d 件" % (
        MANIFEST, out["count"]["artifacts"], out["count"]["images"], out["count"]["not_found"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
