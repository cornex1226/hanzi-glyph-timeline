# -*- coding: utf-8 -*-
"""探测 CUHK 漢語多功能字庫：更大尺寸的图片？使用/版权条款？"""
import re
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
BASE = "https://humanum.arts.cuhk.edu.hk/Lexis/lexi-mf/"


def get(u, ref=None, timeout=40):
    r = urllib.request.Request(u)
    r.add_header("User-Agent", UA)
    if ref:
        r.add_header("Referer", ref)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.status, resp.read()
    except Exception as e:                                   # noqa: BLE001
        return 0, str(e).encode()


def main():
    ref = BASE + "search.php?word=" + urllib.parse.quote("木")
    st, t = get(ref)
    txt = t.decode("utf-8", "replace")
    print("search.php status=%s bytes=%d" % (st, len(t)))

    # 1) 字形图外面有没有包一层指向大图的链接
    pat = re.compile(r"<img[^>]{0,200}src=['\"]([^'\"]*(?:bronze|oracle|silk|archaic)\.php[^'\"]*)", re.I)
    print("字形图 img 数:", len(pat.findall(txt)))
    wrap = re.compile(r"<a[^>]{0,240}href=['\"]([^'\"]+)['\"][^>]{0,120}>\s*<img[^>]{0,160}(?:bronze|oracle|silk)\.php", re.I)
    for m in wrap.finditer(txt):
        print("  A-wrap:", m.group(1)[:120])

    # 2) 试尺寸参数
    for q in ("bronze.php?id=33744&size=big", "bronze.php?id=33744&big=1",
              "bronze.php?id=33744&w=300", "oracle.php?code=E76B&big=1",
              "silk.php?hash=6eff37e878a09b535a4e49dc661a7a2c"):
        st2, b2 = get(BASE + q, ref)
        print("%-52s %s %6d bytes head=%s" % (q, st2, len(b2), b2[:4].hex()))

    # 3) 版权/使用条款
    for p in ("copyright.php", "about.php", "terms.php", "index.php"):
        st3, b3 = get(BASE + p)
        if st3 != 200:
            print("--", p, st3)
            continue
        tt = re.sub(r"<[^>]+>", " ", b3.decode("utf-8", "replace"))
        tt = re.sub(r"\s+", " ", tt)
        idx = tt.find("版權")
        print("--", p, "bytes=%d" % len(b3), "|", (tt[max(0, idx - 120):idx + 420] if idx >= 0 else tt[:260]))


if __name__ == "__main__":
    main()
