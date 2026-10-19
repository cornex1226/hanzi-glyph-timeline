#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 Wikimedia Commons 采集「实物对照」图片（原器照片 / 拓片），供字形卡片对照。

规则
  * 只收位图（jpg / png / tiff 缩略图）；跳过 pdf / djvu / 古籍扫描 / svg。
  * 每个实物最多取 2 张：一张拓片（若有）+ 一张原器照片（若有），不够就只取有的。
  * 下载走 Special:FilePath?width=900 —— upload.wikimedia.org 原图对本机 IP 长期 429。
  * 每条记录都带 credit / license / license_url / commons_title，供页面强制署名。

产物
  docs/artifacts/<kind>/<id>-<n>.<ext>   图片
  docs/data/artifacts.json               清单

用法
  python scripts/collect_artifacts.py            # 全跑（已下载的跳过）
  python scripts/collect_artifacts.py --dry-run  # 只检索不下载
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_IMG = os.path.join(ROOT, "docs", "artifacts")
OUT_JSON = os.path.join(ROOT, "docs", "data", "artifacts.json")
API = "https://commons.wikimedia.org/w/api.php"
THUMB = "https://commons.wikimedia.org/wiki/Special:FilePath/"
UA = "HanziGlyphTimeline/1.0 (learning project; python-urllib)"
WIDTH = 900

# id, kind, names(前端匹配 citation 用), museum, 检索词
ARTIFACTS = [
    # ---------------- 青铜器 16 件 ----------------
    dict(id="da-yu-ding", kind="bronze", names=["大盂鼎"], museum="中国国家博物馆", no="2837",
         q=["大盂鼎", "Da Yu ding"]),
    dict(id="mao-gong-ding", kind="bronze", names=["毛公鼎"], museum="台北故宫博物院", no="2841",
         q=["毛公鼎", "Mao Gong ding"]),
    dict(id="san-shi-pan", kind="bronze", names=["散氏盤", "散氏盘", "散盤"], museum="台北故宫博物院", no="10176",
         q=["散氏盤", "San shi pan", "San Family Plate"]),
    dict(id="da-ke-ding", kind="bronze", names=["大克鼎"], museum="上海博物馆", no="2836",
         q=["大克鼎", "Da Ke ding"]),
    dict(id="li-gui", kind="bronze", names=["利簋"], museum="中国国家博物馆", no="4131",
         q=["利簋", "Li gui"]),
    dict(id="shi-qiang-pan", kind="bronze", names=["史牆盤", "史墙盘", "牆盤"], museum="宝鸡青铜器博物院", no="10175",
         q=["史牆盤", "Shi Qiang pan"]),
    dict(id="hu-ding", kind="bronze", names=["曶鼎"], museum="原器已佚（仅存拓片）", no="2838",
         q=["曶鼎", "曶鼎铭"]),
    dict(id="ban-gui", kind="bronze", names=["班簋"], museum="首都博物馆", no="4341",
         q=["班簋", "Ban gui"]),
    dict(id="duo-you-ding", kind="bronze", names=["多友鼎"], museum="陕西历史博物馆", no="2835",
         q=["多友鼎", "Duo You ding"]),
    dict(id="e-jun-qi-jie", kind="bronze", names=["鄂君啟舟節", "鄂君启舟节", "鄂君啟節"], museum="安徽博物院", no="12113",
         q=["鄂君啟舟節", "鄂君启节", "E Jun Qi jie"]),
    dict(id="jing-you", kind="bronze", names=["靜卣", "静卣"], museum="", no="",
         q=["靜卣", "静卣"]),
    dict(id="wo-fang-ding", kind="bronze", names=["我方鼎"], museum="", no="",
         q=["我方鼎"]),
    dict(id="shi-shou-ding", kind="bronze", names=["史獸鼎", "史兽鼎"], museum="", no="",
         q=["史獸鼎", "史兽鼎"]),
    dict(id="bao-you", kind="bronze", names=["保卣"], museum="", no="",
         q=["保卣"]),
    dict(id="tong-gui-gai", kind="bronze", names=["同簋蓋", "同簋盖"], museum="", no="",
         q=["同簋蓋", "同簋盖"]),
    dict(id="peng-sheng-gui", kind="bronze", names=["倗生簋"], museum="", no="4265",
         q=["倗生簋"]),
    # ---------------- 碑刻 11 通 ----------------
    dict(id="kai-cheng-shi-jing", kind="stele", names=["开成石经", "開成石經"], museum="西安碑林博物馆", no="",
         q=["开成石经", "開成石經", "Kaicheng Stone Classics"]),
    dict(id="xi-ping-shi-jing", kind="stele", names=["熹平石经", "熹平石經"], museum="（残石分藏多家）", no="",
         q=["熹平石经", "熹平石經", "Xiping Stone Classics"]),
    dict(id="zhang-qian-bei", kind="stele", names=["张迁碑", "張遷碑"], museum="泰安岱庙", no="",
         q=["张迁碑", "張遷碑", "Zhang Qian bei", "Stele of Zhang Qian"]),
    dict(id="li-qi-bei", kind="stele", names=["礼器碑", "禮器碑"], museum="曲阜汉魏碑刻陈列馆", no="",
         q=["礼器碑", "禮器碑", "Li Qi bei"]),
    dict(id="shi-chen-bei", kind="stele", names=["史晨碑"], museum="曲阜汉魏碑刻陈列馆", no="",
         q=["史晨碑", "Shi Chen bei"]),
    dict(id="heng-fang-bei", kind="stele", names=["衡方碑"], museum="泰安岱庙", no="",
         q=["衡方碑", "Heng Fang bei"]),
    dict(id="jiu-cheng-gong", kind="stele", names=["九成宫醴泉铭", "九成宮醴泉銘"], museum="（原石在麟游，拓本多家）", no="",
         q=["九成宫醴泉铭", "九成宮醴泉銘", "Jiucheng gong"]),
    dict(id="duo-bao-ta-bei", kind="stele", names=["多宝塔碑", "多寶塔碑"], museum="西安碑林博物馆", no="",
         q=["多宝塔碑", "多寶塔碑", "Duobao ta bei"]),
    dict(id="xuan-mi-ta-bei", kind="stele", names=["玄秘塔碑"], museum="西安碑林博物馆", no="",
         q=["玄秘塔碑", "Xuanmi ta bei"]),
    dict(id="yan-qin-li-bei", kind="stele", names=["颜勤礼碑", "顏勤禮碑"], museum="西安碑林博物馆", no="",
         q=["颜勤礼碑", "顏勤禮碑", "Yan Qinli bei"]),
    dict(id="san-ti-shi-jing", kind="stele", names=["三体石经", "三體石經"], museum="（残石分藏多家）", no="",
         q=["三体石经", "三體石經", "三体石经 魏", "Zhengshi Stone Classics"]),
]

BAD_TITLE = re.compile(r"(\.pdf$|\.djvu$|\.svg$|\.ogg$|\.webm$)", re.I)
BAD_WORD = re.compile(r"(CADAL|NDL|寰宇訪碑錄|寰宇访碑录|金石萃編|金石萃编|djvu)", re.I)
RUBBING_WORD = re.compile(r"(inscription|rubbing|拓|铭文|銘文|拓本|拓片)", re.I)


def api(params, retries=5, pace=1.2):
    params = dict(params)
    params.update({"format": "json", "formatversion": "2"})
    url = API + "?" + urllib.parse.urlencode(params)
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=45) as r:
                body = r.read().decode("utf-8", "replace")
            try:
                return json.loads(body)
            except ValueError:
                last = "非 JSON 响应"
        except urllib.error.HTTPError as e:
            last = "HTTP %s" % e.code
            if e.code in (429, 502, 503, 504):
                time.sleep(min(3 * (2 ** i), 60))
                continue
            raise
        except Exception as e:  # noqa: BLE001
            last = str(e)
        time.sleep(min(3 * (2 ** i), 60))
    print("    [放弃] %s" % last)
    time.sleep(pace)
    return None


def search(q):
    r = api({"action": "query", "list": "search", "srsearch": q,
             "srnamespace": "6", "srlimit": "8"})
    return [x["title"] for x in ((r or {}).get("query", {}) or {}).get("search", [])]


def imageinfo(titles):
    if not titles:
        return []
    r = api({"action": "query", "titles": "|".join(titles), "prop": "imageinfo",
             "iiprop": "url|size|mime|extmetadata", "iiurlwidth": str(WIDTH)})
    out = []
    for p in ((r or {}).get("query", {}) or {}).get("pages", []):
        ii = (p.get("imageinfo") or [{}])[0]
        if not ii:
            continue
        em = ii.get("extmetadata", {}) or {}

        def g(k):
            v = em.get(k) or {}
            return re.sub(r"<[^>]+>", "", str(v.get("value", ""))).strip()

        mime = (ii.get("mime") or "").lower()
        if mime not in ("image/jpeg", "image/png", "image/tiff"):
            continue
        out.append(dict(
            title=p["title"],
            mime=mime,
            width=ii.get("width") or 0,
            height=ii.get("height") or 0,
            thumb=ii.get("thumburl") or "",
            desc=(ii.get("descriptionurl") or ""),
            credit=g("Artist") or g("Credit"),
            license=g("LicenseShortName"),
            license_url=g("LicenseUrl"),
            meta=json.dumps(em, ensure_ascii=False)[:0],
        ))
    return out


def score(it):
    t = it["title"]
    s = 0
    if BAD_TITLE.search(t) or BAD_WORD.search(t):
        return -1
    if RUBBING_WORD.search(t):
        s += 30            # 拓片优先：字形对照最有用
    lic = (it["license"] or "").lower()
    if "public domain" in lic or lic.startswith("pd"):
        s += 25
    elif "cc0" in lic:
        s += 22
    elif "cc by" in lic:
        s += 12
    if it["width"] >= 1200:
        s += 10
    elif it["width"] >= 700:
        s += 5
    if not it["credit"]:
        s -= 3
    return s


def download(name, dest):
    url = THUMB + urllib.parse.quote(name) + "?width=%d" % WIDTH
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                ctype = (r.headers.get("Content-Type") or "").lower()
                data = r.read()
            if not data or len(data) < 800:
                raise ValueError("响应过小 %d 字节" % len(data))
            ext = ".jpg" if "jpeg" in ctype else (".png" if "png" in ctype else ".png")
            real = dest + ext
            with open(real, "wb") as fh:
                fh.write(data)
            return real, len(data)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            time.sleep(min(3 * (2 ** i), 40))
        except Exception:  # noqa: BLE001
            time.sleep(min(3 * (2 ** i), 40))
    raise RuntimeError("下载失败：%s" % name)


def main():
    dry = "--dry-run" in sys.argv
    out = []
    seen_titles = {}
    total_img = 0
    for a in ARTIFACTS:
        print("\n[%s] %s" % (a["id"], a["names"][0]))
        cands = {}
        for q in a["q"]:
            for t in search(q):
                cands.setdefault(t, True)
            time.sleep(1.0)
        titles = list(cands.keys())
        if not titles:
            print("    -> 未检索到任何文件")
            continue
        info = imageinfo(titles[:20])
        info = [x for x in info if score(x) >= 0]
        info.sort(key=score, reverse=True)
        if not info:
            print("    -> 全部候选被过滤")
            continue
        # 一张拓片 + 一张原器照
        rub = [x for x in info if RUBBING_WORD.search(x["title"])]
        obj = [x for x in info if not RUBBING_WORD.search(x["title"])]
        pick = []
        if rub:
            pick.append(rub[0])
        if obj and len(pick) < 2:
            pick.append(obj[0])
        if not pick:
            pick = info[:1]
        images = []
        for n, it in enumerate(pick, 1):
            already = seen_titles.get(it["title"])
            if already:
                print("    = 复用 %s" % it["title"])
                images.append(dict(already))
                continue
            print("    + %-46s %-14s %sx%s  %s"
                  % (it["title"][:46], it["license"], it["width"], it["height"], it["credit"][:24]))
            if dry:
                images.append(dict(file="", image_kind="rubbing" if RUBBING_WORD.search(it["title"]) else "object",
                                   credit=it["credit"], license=it["license"], license_url=it["license_url"],
                                   commons_title=it["title"], description_url=it["desc"],
                                   width=it["width"], height=it["height"]))
                continue
            stem = "%s-%d" % (a["id"], n)
            dest = os.path.join(OUT_IMG, a["kind"], stem)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            try:
                real, nbytes = download(it["title"], dest)
            except Exception as e:  # noqa: BLE001
                print("    ! 下载失败 %s (%s)" % (it["title"], e))
                continue
            rel = os.path.relpath(real, ROOT).replace("\\", "/")
            rec = dict(file=rel, bytes=nbytes,
                       image_kind="rubbing" if RUBBING_WORD.search(it["title"]) else "object",
                       credit=it["credit"], license=it["license"], license_url=it["license_url"],
                       commons_title=it["title"], description_url=it["desc"],
                       width=it["width"], height=it["height"])
            seen_titles[it["title"]] = rec
            images.append(rec)
            total_img += 1
            time.sleep(1.2)
        if images:
            out.append(dict(id=a["id"], kind=a["kind"], names=a["names"],
                            museum=a["museum"], integrated_no=a["no"], images=images))

    manifest = dict(
        generated_by="collect_artifacts.py（Wikimedia Commons 实物对照图）",
        source="Wikimedia Commons",
        note="本清单的图片是文物原件照片或拓片，仅用于与本站摹写字形对照；"
             "每条都标注了拍摄者/作者、许可与 Commons 原始页面，署名义务以此为准。",
        width_requested=WIDTH,
        count=len(out),
        images=total_img,
        artifacts=out,
    )
    if dry:
        print("\n[dry-run] 命中实物 %d 个，未下载" % len(out))
        return
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    print("\n[写出] %s（%d 个实物 / %d 张图）" % (OUT_JSON, len(out), total_img))
    missing = [a["names"][0] for a in ARTIFACTS if a["id"] not in {x["id"] for x in out}]
    if missing:
        print("[未找到可用实物图] " + "、".join(missing))


if __name__ == "__main__":
    main()
