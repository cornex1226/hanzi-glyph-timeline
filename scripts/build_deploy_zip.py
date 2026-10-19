# -*- coding: utf-8 -*-
"""按运行期清单打包部署用静态文件。

清单来源不是「猜」，而是从站点自身的引用反推：
  - index.html 的 <link>/<script>
  - assets/app.js 的 INDEX_URL / charUrl
  - docs/data/chain/*.json 里每一条 glyph_images[].local_file 与 zdic_glyphs[].local_file
并在打包前做大小写敏感校验（Windows 不区分、Linux 托管区分）。
"""
import json
import os
import sys
import zipfile

ROOT = r"D:\DSHworkplace\website"
OUTDIR = os.path.join(ROOT, "dist")
ZIP = os.path.join(OUTDIR, "hanzi-glyph-timeline-deploy.zip")
CHAIN = os.path.join(ROOT, "docs", "data", "chain")

# ---------------------------------------------------------------- 磁盘真实路径
disk = set()
for dp, dn, fn in os.walk(ROOT):
    parts = dp.split(os.sep)
    if ".git" in parts or "dist" in parts:
        dn[:] = []
        continue
    for f in fn:
        disk.add(os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, "/"))
print("磁盘文件（不含 .git/dist）:", len(disk))

# ---------------------------------------------------------------- 运行期依赖
files = ["index.html", "assets/app.js", "assets/style.css"]

idx = json.load(open(os.path.join(CHAIN, "index.json"), encoding="utf-8"))
chars = [c["char"] for c in idx["chars"]]
files.append("docs/data/chain/index.json")
files += ["docs/data/chain/%s.json" % c for c in chars]

refs = set()
n_commons = n_zdic = 0
for c in chars:
    frag = json.load(open(os.path.join(CHAIN, c + ".json"), encoding="utf-8"))
    obj = frag["chars"][0]
    for st in obj["stages"]:
        for g in st["glyph_images"]:
            refs.add(g["local_file"])
            n_commons += 1
    for g in obj["zdic_glyphs"]:
        refs.add(g["local_file"])
        n_zdic += 1
files += sorted(refs)

# 图集里另有 2 个矢量原件：界面不直接引用，但在 data 的 legacy_svg_files 中著录
LEGACY = ["docs/glyphs/oracle/云-oracle.svg", "docs/glyphs/seal/云-seal.svg"]
files += LEGACY

# 实物对照：抽屉里的「实物对照」用 artifacts.json 的 names 去命中著录 citation，
# 所以清单与图片都是运行期依赖，必须一起打包（没有该文件时静默跳过）。
ART_JSON = "docs/data/artifacts.json"
ART_REFS = []
if os.path.exists(os.path.join(ROOT, ART_JSON)):
    files.append(ART_JSON)
    _art = json.load(open(os.path.join(ROOT, ART_JSON), encoding="utf-8"))
    for _a in _art.get("artifacts", []):
        for _im in _a.get("images", []):
            if _im.get("file"):
                ART_REFS.append(_im["file"])
    files += ART_REFS
    print("实物对照: %d 个实物 / %d 张图" % (len(_art.get("artifacts", [])), len(ART_REFS)))
else:
    print("实物对照: 未找到 %s（跳过）" % ART_JSON)

files = sorted(set(files))
print("引用条数: Commons %d + 汉典 %d = %d" % (n_commons, n_zdic, n_commons + n_zdic))
print("运行期文件清单:", len(files))

# ---------------------------------------------------------------- 大小写 / 存在性
lower_map = {}
for d in disk:
    lower_map.setdefault(d.lower(), []).append(d)

missing, case_bad = [], []
for f in files:
    if f in disk:
        continue
    cand = lower_map.get(f.lower())
    if cand:
        case_bad.append((f, cand[0]))
    else:
        missing.append(f)

print()
print("存在性检查 -> 缺失 %d 个" % len(missing))
for m in missing[:20]:
    print("   缺:", m)
print("大小写检查 -> 不一致 %d 个" % len(case_bad))
for a, b in case_bad[:20]:
    print("   引用: %s" % a)
    print("   实际: %s" % b)

if missing or case_bad:
    print()
    print("!! 校验未通过，已中止打包（避免线上裂图）")
    sys.exit(1)

# ---------------------------------------------------------------- 打包
os.makedirs(OUTDIR, exist_ok=True)
if os.path.exists(ZIP):
    os.remove(ZIP)

total_raw = 0
with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for f in files:
        p = os.path.join(ROOT, f.replace("/", os.sep))
        total_raw += os.path.getsize(p)
        z.write(p, arcname=f)

zsize = os.path.getsize(ZIP)
print()
print("输出:", ZIP)
print("文件数: %d     原始大小: %.2f MB     压缩后: %.2f MB" % (len(files), total_raw / 1048576, zsize / 1048576))

# ---------------------------------------------------------------- 回读校验
with zipfile.ZipFile(ZIP) as z:
    bad = z.testzip()
    names = z.namelist()
print("zip 完整性: %s" % ("OK" if bad is None else ("损坏于 " + bad)))
print("zip 内条目: %d" % len(names))
leak = [n for n in names if n.startswith(".git") or "/research/" in n or n.startswith("research/")
        or n.endswith(".md") or n.endswith(".py") or n.endswith(".bat") or "/provenance/" in n
        or n.startswith("scripts/") or n == "dist/"]
print("不该出现的内容: %d 个" % len(leak))
for n in leak[:20]:
    print("   !!", n)
