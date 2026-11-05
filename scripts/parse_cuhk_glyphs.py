# -*- coding: utf-8 -*-
"""把 CUHK《漢語多功能字庫》单字页里的「逐字字形图」抽出来。

每张图都是 75x75，出处写在 onmouseover 的 tooltip 里，例如：
    <img src='bronze.php?id=33744'
         onmouseover="mouseoverlayer(1, '曶鼎<font size=-1>[西周中期]<br/>(CHANT:2838)</font>')">
    <img src='/Lexis/lexi-mf/silk/6728-1325220115.jpg' ... '上博竹書一．孔子詩論．12')">
    <img src='oracle.php?code=E76B' onmouseover="mouseoverlayer(1, '甲骨文合集<br/>...')">

注意：img 标签的属性里含有 `>`（`<font size=-1>`），所以不能简单用 `[^>]*>`
去匹配——必须尊重引号。
"""
import html as htmllib
import re

IMG_RE = re.compile(r"""<img\b(?:[^>"']|"[^"]*"|'[^']*')*>""", re.I)
SRC_RE = re.compile(r"""src\s*=\s*['"]([^'"]+)['"]""", re.I)
TIP_RE = re.compile(r"""onmouseover\s*=\s*["']mouseoverlayer\(\s*\d+\s*,\s*'(.*?)'\s*\)""", re.I | re.S)
TAG_RE = re.compile(r"<[^>]+>")
CHANT_RE = re.compile(r"CHANT\s*[:：]\s*([0-9A-Za-z\-]+)", re.I)
ERA_RE = re.compile(r"\[([^\]]{1,12})\]")
CODE_RE = re.compile(r"(?:合|集成|英|屯南|合集|包山|郭店|清華|上博)\s*[》]?\s*[:：]?\s*([0-9]{2,6})")


def clean_tip(s):
    """tooltip → 纯文本一行：'曶鼎 [西周中期] (CHANT:2838)'"""
    s = htmllib.unescape(s or "")
    s = s.replace("<br/>", " ").replace("<br>", " ")
    s = TAG_RE.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip(" ?k　")


def stage_of(src):
    s = src.lower()
    if "oracle.php" in s:
        return "oracle", "甲骨文"
    if "bronze.php" in s:
        return "bronze", "金文"
    if "/silk/" in s or "silk.php" in s:
        return "slip", "简帛"
    if "/archaic/" in s:
        return "other", "古文字（陶文/璽印）"
    if "kangxiarchaic.php" in s:
        return "seal", "小篆（康熙圖）"
    if "seal.php" in s:
        return "seal", "小篆"
    return None, None


def parse(html_text):
    """返回 [{src, tip, stage, stage_cn, artifact, era, ref}]，按页面顺序。"""
    out, seen = [], set()
    for m in IMG_RE.finditer(html_text):
        tag = m.group(0)
        sm = SRC_RE.search(tag)
        if not sm:
            continue
        src = sm.group(1).strip()
        stage, stage_cn = stage_of(src)
        if not stage or src in seen:
            continue
        seen.add(src)
        tm = TIP_RE.search(tag)
        tip = clean_tip(tm.group(1) if tm else "")
        # 器名 = tip 里 '[' 之前的部分
        artifact = re.split(r"\[", tip)[0].strip()
        era = (ERA_RE.search(tip).group(1) if ERA_RE.search(tip) else "")
        ref = (CHANT_RE.search(tip).group(1) if CHANT_RE.search(tip) else "")
        out.append({
            "src": src, "tip": tip, "stage": stage, "stage_cn": stage_cn,
            "artifact": artifact, "era": era, "ref": ref,
        })
    return out


if __name__ == "__main__":
    import sys
    txt = open(sys.argv[1], encoding="utf-8").read()
    rows = parse(txt)
    print("共 %d 张逐字字形图" % len(rows))
    for r in rows:
        print("%-12s %-28s %-10s %s" % (r["stage_cn"], r["tip"][:28], r["ref"], r["src"][:56]))
