# -*- coding: utf-8 -*-
"""探测：能不能拿到「就某个字、就某件实物」的逐字字形图（而不是整器拓片）。

判定标准：返回内容里既有逐字字形图 URL，又能取到非零字节的图片。
候选源：
  1. CUHK 漢語多功能字庫  word=<字>
  2. 汉典 zdic.net/hans/<字>（已知是摹写线图，作对照）
"""
import re
import sys
import urllib.error
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def get(url, timeout=40, referer=None):
    req = urllib.request.Request(url)
    req.add_header("User-Agent", UA)
    req.add_header("Accept-Language", "zh-CN,zh;q=0.9")
    if referer:
        req.add_header("Referer", referer)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, b"", {}
    except Exception as e:                                   # noqa: BLE001
        return 0, str(e).encode(), {}


def probe_cuhk(ch):
    url = "https://humanum.arts.cuhk.edu.hk/Lexis/lexi-mf/search.php?word=" + urllib.parse.quote(ch)
    st, body, _ = get(url)
    txt = body.decode("utf-8", "replace")
    print("[CUHK] %s status=%s bytes=%d" % (ch, st, len(body)))
    if not body:
        return
    imgs = re.findall(r'<img[^>]+src="([^"]+)"', txt, re.I)
    keep = [u for u in imgs if re.search(r'(oracle|bronze|glyph|pic|\.png|\.jpg|\.gif)', u, re.I)]
    print("  img 总数=%d，可疑字形图=%d" % (len(imgs), len(keep)))
    for u in keep[:8]:
        print("   ", u)
    # 页面里是否出现片号/器名
    for pat in (r"合集[^<\s]{1,10}", r"集成[^<\s]{1,10}", r"甲骨", r"金文"):
        m = re.findall(pat, txt)
        if m:
            print("   命中 %s ×%d 例：%s" % (pat, len(m), m[:3]))
    # 取第一张可疑图，看能不能下载
    for u in keep[:3]:
        full = urllib.parse.urljoin(url, u)
        st2, b2, h2 = get(full, referer=url)
        print("   试取 %s -> %s %d bytes %s" % (full[:110], st2, len(b2), h2.get("Content-Type", "")))
        if len(b2) > 2000:
            print("   ★ 可用：%s" % full[:150])
            break


def probe_zdic(ch):
    url = "https://zdic.net/hans/" + urllib.parse.quote(ch)
    st, body, _ = get(url)
    txt = body.decode("utf-8", "replace")
    print("[ZDIC] %s status=%s bytes=%d" % (ch, st, len(body)))
    imgs = re.findall(r'https://img\.zdic\.net/[^"\'\s]+\.(?:svg|gif|png|jpg)', txt)
    print("  图片 URL=%d，样例=%s" % (len(imgs), imgs[:3]))


if __name__ == "__main__":
    import urllib.parse  # noqa: F401
    for ch in (sys.argv[1:] or ["木", "鼎"]):
        probe_cuhk(ch)
        probe_zdic(ch)
        print("-" * 60)
