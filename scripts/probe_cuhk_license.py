# -*- coding: utf-8 -*-
"""读 CUHK 字库的「使用凡例」「免責聲明」，看是否允许引用字形图。"""
import re
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
BASE = "https://humanum.arts.cuhk.edu.hk/Lexis/lexi-mf/"


def get(u):
    r = urllib.request.Request(u)
    r.add_header("User-Agent", UA)
    try:
        with urllib.request.urlopen(r, timeout=40) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except Exception as e:                                   # noqa: BLE001
        return 0, str(e)


def plain(html):
    t = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.I)
    t = re.sub(r"<style[\s\S]*?</style>", " ", t, flags=re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t)


st, idx = get(BASE + "index.php")
print("index", st, len(idx))
links = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>([^<]{1,20})</a>', idx)
want = ("使用凡例", "免責聲明", "私隱政策", "鸣谢", "鳴謝", "字庫統計")
for href, txt in links:
    if txt.strip() in want:
        print("LINK", txt.strip(), "->", href)

for key in ("使用凡例", "免責聲明"):
    for href, txt in links:
        if txt.strip() == key:
            url = urllib.parse.urljoin(BASE, href)
            st2, page = get(url)
            body = plain(page)
            print("\n==== %s %s (%d chars) ====" % (key, url, len(body)))
            print(body[:1400])
            break
