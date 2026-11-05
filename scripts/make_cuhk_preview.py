# -*- coding: utf-8 -*-
"""生成「CUHK 逐字字形图」效果预览页（静态 HTML，不需要服务器）。"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "docs", "data", "cuhk_glyphs.json")
OUT = os.path.join(ROOT, "research", "cuhk_preview.html")

STAGE_ORDER = ["oracle", "bronze", "slip", "other", "seal"]
STAGE_CN = {
    "oracle": ("甲骨文", "商代甲骨刻辞"),
    "bronze": ("金文", "商周青铜器铭文"),
    "slip": ("简帛", "战国秦汉简牍帛书"),
    "other": ("古文字", "古陶文 · 古玺"),
    "seal": ("小篆", "《说文》系篆形（康熙图）"),
}


def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def card(r):
    ref = ""
    if r["ref"] and r["stage"] == "bronze":
        ref = "集成 %s" % r["ref"]
    elif r["ref"]:
        ref = "CHANT %s" % r["ref"]
    art = r["artifact"] or r["caption"]
    era = ("［%s］" % r["era"]) if r["era"] else ""
    return (
        '<figure class="g">'
        '<img src="../%s" alt="%s">'
        '<figcaption><b>%s</b>%s%s</figcaption>'
        "</figure>" % (
            esc(r["local_file"]), esc(art),
            esc(art), esc(era),
            ("<br>" + esc(ref)) if ref else "",
        )
    )


def section(ch, recs):
    by = {}
    for r in recs:
        by.setdefault(r["stage"], []).append(r)
    out = ['<section class="chr">', '<h2><span class="big">%s</span> 共 %d 张逐字图 <span class="sub">每张就是这个字在那件实物上的样子</span></h2>' % (esc(ch), len(recs))]
    for st in STAGE_ORDER:
        items = by.get(st) or []
        if not items:
            continue
        cn, era = STAGE_CN[st]
        out.append('<div class="row"><div class="rh"><b>%s</b><span>%s</span><i>%d 张</i></div><div class="rbody">' % (cn, era, len(items)))
        for r in items[:14]:
            out.append(card(r))
        if len(items) > 14:
            out.append('<div class="more">另有 %d 张</div>' % (len(items) - 14))
        out.append("</div></div>")
    out.append("</section>")
    return "".join(out)


def main():
    doc = json.load(open(MANIFEST, encoding="utf-8"))
    recs = doc["records"]
    by_char = {}
    for r in recs:
        by_char.setdefault(r["char"], []).append(r)

    # 对比区：散氏盤整幅拓片 vs 散氏盤上的「木」
    san = [r for r in recs if r["char"] == "木" and r["stage"] == "bronze" and "散氏" in r["artifact"]]
    cmp_html = ""
    if san and os.path.exists(os.path.join(ROOT, "docs/artifacts/bronze/san-shi-pan-1.jpg")):
        cmp_html = """
<section class="cmp">
  <h2>为什么换：同一个「木」，两种给法</h2>
  <div class="cmpbody">
    <figure class="cmpa">
      <img src="../docs/artifacts/bronze/san-shi-pan-1.jpg" alt="散氏盤整幅拓片">
      <figcaption><b>现在的做法</b>：散氏盤整幅拓片（约 350 字）——<b>你能找到一个「木」吗？</b></figcaption>
    </figure>
    <figure class="cmpb">
      <img src="../%s" alt="散氏盤上的木">
      <figcaption><b>换成的做法</b>：就是散氏盤上的那个「木」，75×75，放大约 3 倍<br>
      <span class="mono">散氏盤［西周晚期］集成 10176</span></figcaption>
    </figure>
  </div>
</section>""" % esc(san[0]["local_file"])

    chars = ["木", "鼎", "水", "火", "土", "金", "人", "学"]
    body = [section(c, by_char[c]) for c in chars if c in by_char]

    html = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>CUHK 逐字字形图 · 效果预览</title>
<link rel="stylesheet" href="../assets/style.css">
<style>
  body{background:var(--paper);margin:0;padding:26px 30px 60px;font-family:var(--sans);color:var(--ink)}
  .top{max-width:1580px;margin:0 auto 18px;border-bottom:1px solid var(--line);padding-bottom:14px}
  .top h1{margin:0 0 6px;font-size:20px;letter-spacing:.5px}
  .top p{margin:0;color:var(--muted);font-size:12.5px;line-height:1.8}
  .cmp,.chr{max-width:1580px;margin:22px auto;background:#fff;border:1px solid var(--line);border-radius:12px;padding:18px 20px}
  .cmp h2,.chr h2{margin:0 0 14px;font-size:14px;letter-spacing:1px;color:var(--gold-deep);font-weight:600}
  .chr h2 .big{font-family:var(--kai);font-size:30px;color:var(--ink);margin-right:10px;vertical-align:-3px}
  .chr h2 .sub{font-size:11.5px;color:var(--muted);letter-spacing:0;font-weight:400}
  .cmpbody{display:grid;grid-template-columns:1fr 320px;gap:22px;align-items:start}
  .cmpa img{max-width:100%;max-height:420px;object-fit:contain;border:1px solid var(--line-2);border-radius:8px;background:#faf8f5}
  .cmpb img{width:236px;height:236px;object-fit:contain;border:1px solid var(--line-2);border-radius:8px;background:#fff;image-rendering:auto}
  figcaption{font-size:12px;line-height:1.7;color:var(--ink-2);margin-top:8px}
  .cmpb{text-align:center}
  .mono{font-family:ui-monospace,Consolas,monospace;font-size:11px;color:var(--muted)}
  .row{display:grid;grid-template-columns:120px 1fr;gap:14px;padding:12px 0;border-top:1px solid var(--line-2)}
  .row:first-of-type{border-top:0}
  .rh b{display:block;font-size:13px;color:var(--ink)}
  .rh span{display:block;font-size:10.5px;color:var(--muted);line-height:1.5;margin-top:2px}
  .rh i{display:block;font-size:10.5px;color:var(--gold-deep);font-style:normal;margin-top:4px}
  .rbody{display:flex;flex-wrap:wrap;gap:10px}
  .g{margin:0;width:104px;text-align:center}
  .g img{width:104px;height:104px;object-fit:contain;background:#fff;border:1px solid var(--line);border-radius:8px}
  .g figcaption{font-size:10px;line-height:1.45;color:var(--muted);margin-top:5px;word-break:break-all}
  .g figcaption b{color:var(--ink-2);font-weight:600}
  .more{font-size:11px;color:var(--muted);align-self:center}
</style></head>
<body>
<div class="top">
  <h1>CUHK《漢語多功能字庫》逐字字形图 · 效果预览</h1>
  <p>每张图 =「这个字在这一件实物上的样子」，都带器名／时代／集成号或简牍篇名＋简号。源图只有 75×75，这里按约 1.4 倍显示。
  版权：站方页脚为「© 版權所有」，仅作学习引用。</p>
</div>
@@CMP@@
@@BODY@@
</body></html>"""
    html = html.replace("@@CMP@@", cmp_html).replace("@@BODY@@", "".join(body))

    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html)
    print("[写出] %s  %d bytes  字=%s" % (OUT, os.path.getsize(OUT), ",".join(chars)))


if __name__ == "__main__":
    main()
