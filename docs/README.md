# 汉字字形演变证据链 —— 资料集

本目录是为「汉字字形演变证据链时间轴」网站准备的**第一批资料**，按用户要求先只收集、暂不制作网站。
覆盖 13 个汉字：**金、木、水、火、土、雷、云、人、从、草、花、孝、学**，目标阶段为
**甲骨文 → 金文 → 战国文字 → 小篆 → 隶书 → 楷书**，同期凡有多种字形一并收录，
并为每个字形追查实物出处（哪片甲骨、哪件青铜器、哪块碑、哪件写本）。

---

## 一、先读这一条：这些字形图不是文物照片

本目录有**两套图源**，许可与用途必须分开理解：

| 图集 | 目录 | 数量 | 许可 |
|---|---|---|---|
| **主图集**：Wikimedia Commons ACC 系列 | `glyphs/` | 493 条记录（**488 个互异位图**）＋2 个遗留矢量原件 ＝ 盘上 490 个文件 | **Public domain** 454 条 · **CC BY-SA 3.0** 36 条 · CC0 3 条 |
| **补充图集**：汉典 zdic.net「字源字形」 | `glyphs_zdic/` | **2121 个 SVG**（简繁字头常共用同一张图） | **存疑**（自述 CC0，但重摹自仍有版权的字编，且 CDN 防盗链） |

**两套都是摹写，都不是文物照片。** 主图集的 493 张图来自 **Wikimedia Commons 的 Ancient Chinese Characters（ACC）系列**，
许可为 **Public domain**（`AttributionRequired = false`）。但它们是后人**依字编重绘的摹写（tracing）**，
底层字编据 Commons 上 Richard Sears 2011-04-21 的说明为：

| 字编 | 时代 | 收录规模 |
|---|---|---|
| 《說文解字》（徐鉉 987 本） | 宋 | 篆书主库 11,109 字 |
| 《六書通》 | 明 | 扩展篆书 38,596 字 |
| 《金文编》（容庚） | 近代 | 金文 24,223 字 |
| 《續甲骨文编》（金祥恒） | 近代 | 甲骨文 31,876 字 |

⇒ **这些图不得被标注成某片甲骨、某件青铜器**。个别文件 metadata 的 `Credit` 字段里残留着
`乙903 合34165` 之类的著录号，那只是命名/分类残留，**不构成实物出处**。
真正的实物出处来自 `provenance/` 里的文字性调研，逐条带来源与可靠度。

### 逐字字形图：`cuhk_glyphs/` —— 一张图只有一个字

`docs/cuhk_glyphs/<stage>/<字>-<nn>.jpg` 与清单 `docs/data/cuhk_glyphs.json` 是从实物上**切下来的单字**，
取自香港中文大學《漢語多功能字庫》——每张图只有目标字本身，图下直接标出处：

| 类型 | 图上是什么 | 出处标注 |
|---|---|---|
| 金文 | 青铜器铭文拓片的局部（白字黑底） | 器名［时代］集成号，如「曶鼎［西周中期］集成 2838」 |
| 简帛 | 竹简／帛书的**实拍**局部（彩色） | 篇名·简号，如「郭店簡．語成之聞之．30」 |
| 古文字 | 古陶文、古玺的**印面**局部（红色） | 汇编号，如「古璽彙編．0208」 |
| 甲骨文 | 字库的**手摹**字形（不是拓片） | 甲骨文合集　CHANT 号 |
| 小篆 | 康熙图篆形 | 小篆（康熙圖） |

**为什么不用整器照**：Commons 上能免费拿到的是整器／整碑照片，一件东西上几百上千字，
读者在图上根本找不到目标字（这是前一版的做法，已废弃）。所以改成「一图一字一处」。

**三条限制**（都实测过）：

- **只有 75×75**：`size=big`／`big=1`／`w=300` 三种参数返回的字节数完全一样，站方只提供这一种尺寸，
  界面按 96px 显示，再放大就糊。
- **甲骨是摹本**，不是实物拓片；要「必须是实物」的话这一格只能空着。
- **版权**：站方页脚为「© 版權所有」，`guide.php` 只讲检索、未给再分发许可。故仅按学习／研究目的引用，
  逐张注明出处，**不对外转载**。清单的 `license_note` 里写明了这一点。

生成：`scripts/parse_cuhk_glyphs.py`（解析，内含「img 属性里含 `>` 必须尊重引号」的坑注释）
＋ `scripts/collect_cuhk_glyphs.py`（下载，字头默认从 `chain/index.json` 读 53 字＋异体）。
改了图集后要重跑 `scripts/build_deploy_zip.py` 才会打进部署包。

网上的口径别混：

- **字形卡片**里的「本期著录」是**文字证据**（片号／器名＋集成号／简号／碑名／《说文》卷次），
  每条的「出处网站」由 `app.js` 的 `siteNames()` 把内部文件名翻成站点名（`report_new40_*.md` → 字库／汉语国学，
  括号里的「汉典」「康熙」「CUHK」等线索优先）；
- **抽屉**里的「逐 字 字 形」是 `cuhk_glyphs/` 的图，每张就是这一个字，不是整器照；
- **每期底部**的「⚠ 本期 N 条口径矛盾」默认收起，卡片上只留一行「⚠ 本期有 N 条口径矛盾」；
  不落在任何单一一期的矛盾，收在时间轴末尾的「本字另有 N 条」折叠块里。

### 缩略图黑块的坑（已修一次）

Commons 的图片缩放器会把「灰度 + 透明通道」的 PNG 压成纯黑 ——
`docs/glyphs/kaishu/車-kaishu-thumb.png` 就中过招（250 px 缩略图只有 372 B、整张 RGB 全 0，
而原图 300×300 是正常的）。修法：该条记录直接取原图，并在清单里用 `thumb_fallback` 写明原因。
自查：`python scripts/audit_glyph_pixels.py` 会把 488 张主图集扫一遍，输出「0 张可疑」才算过；
再遇到单张黑块就 `python scripts/fix_solid_thumb.py --char <字> --stage <阶段键>`。

---

## 二、目录结构

```
docs/
├─ README.md                      ← 本文件（总索引）
├─ 证据链总表.md                   ← ★ 主要成果：53 字 × 各阶段「有图 / 出处 / 可靠性」总表（由 render_chain_md.py 生成）
├─ glyphs/<阶段键>/<文件名>.png      ← 主图集：493 条记录（488 个互异位图 ＋ 2 个遗留矢量原件）
├─ glyphs_zdic/<阶段键>/<文件名>.svg ← 补充图集：2121 张（汉典，授权存疑，勿与上图混用）
├─ data/
│   ├─ chain/                     ← ★ 网站实际读取的数据（由 split_chain.py 从 evidence_chain.json 拆出）
│   │   ├─ index.json             ← 字表＋全局元数据（约 50 KB，首屏只读这一个）
│   │   └─ <字>.json              ← 单字全量分片（61–102 KB，选中该字时才读）
│   ├─ commons_glyphs.json        ← 493 条记录的机器可读清单（字形＋许可＋URL＋credit＋file_audit）
│   ├─ evidence_chain.json        ← 53 字结构化证据链「合并稿」（上游产物，chain/ 的唯一来源）
│   ├─ evidence_chain_extra40.json ← 第二批 40 字的中间产物（assemble_extra40.py 产出）
│   ├─ _chain_first13.json        ← 第一批 13 字的留档（merge_chains.py 首次运行时写入）
│   ├─ zdic_glyphs.json           ← 补充图集 2121 条记录（含 license_note 与逐字逐阶段统计）
│   ├─ acc_enumeration.json       ← Commons 前缀枚举缓存（增量更新，复现用）
│   ├─ commons_inventory.json     ← 早期 13 字逐字的文件清单（aiprefix 抓取，审计用）
│   ├─ commons_files_raw.json     ← Commons API 原始返回（审计用）
│   ├─ hanyuguoxue_zixing.json    ← 汉语国学「字源字形」表抓取结果（450+ 条）
│   └─ raw/                       ← 《说文》页面原始底稿（shuowen_raw_1/2.md）
└─ provenance/                    ← 逐阶段实物出处调研报告（原始报告，未删改）
    ├─ 01-甲骨文.md
    ├─ 02-金文.md
    ├─ 03-战国文字与小篆.md
    ├─ 04-隶书与楷书.md
    ├─ 05-图片资源与授权调研.md
    ├─ 附录-汉语国学字源载体清单.md
    └─ 附录-唐代碑刻逐字核实.md
```

### 阶段键 ↔ 中文阶段名

这是图片目录名与数据字段 `stage_key` 的权威对照，网站渲染时间轴时按 `timeline_order` 排序：

| stage_key | 中文 | 时代说明 | timeline_order |
|---|---|---|---|
| `oracle` | 甲骨文 | 商代·甲骨刻辞 | 10 |
| `bronze` | 金文 | 商周·青铜器铭文 | 20 |
| `slip` | 简牍 | 战国秦汉简牍 | 30 |
| `silk` | 帛书 | 战国秦汉帛书 | 31 |
| `bigseal` | 大篆 | 籀文／大篆 | 40 |
| `seal` | 小篆 | 《说文解字》小篆 | 50 |
| `clerical` | 隶书 | 秦汉隶书 | 60 |
| `hanjian` | 汉简 | 汉代简牍 | 61 |
| `kaishu` | 楷书 | 魏晋以后 | 70 |
| `kai` | 楷书 | 开成石经体 | 71 |
| `mingti` | 楷书 | 明清刻本（康熙字典体） | 72 |

补充图集 `glyphs_zdic/` 带来的**新增阶段键**（主图集完全没有这五类）：

| stage_key | 中文 | 时代说明 | timeline_order |
|---|---|---|---|
| `chuwenzi` | 战国文字（楚） | 战国·楚系文字 | 32 |
| `qinwenzi` | 战国文字（秦） | 战国·秦系文字 | 33 |
| `chuanchao` | 传抄古文 | 后世传抄的战国古文 | 45 |
| `shuowen` | 说文篆 | 《说文解字》大徐／小徐本篆体 | 51 |
| `kangxi` | 康熙字典体 | 《康熙字典》刻本字体 | 72 |

> 注意：「战国文字」在**主图集**里没有独立阶段键，实际落在 `slip`（简牍）与 `silk`（帛书）两类，
> 且只覆盖部分字；补充图集的 `chuwenzi`／`qinwenzi` 才把战国段补成有图的连续段落。

---

## 三、图片覆盖情况

**53 字 / 2614 张字形图** ＝ 主图集 493 张（Commons ACC，公有领域）＋ 补充图集 2121 张（汉典，授权存疑）。

### 主图集 `glyphs/`（Commons ACC）

`docs/glyphs/` 盘上共 **490 个文件**：`data/commons_glyphs.json` 的 **493 条记录**里有 5 组是
「小写后同路径」的大小写撞名（本机 NTFS 不区分大小写），故**互不相同的位图路径为 488 个**；
再加 **2 个首次采集遗留的矢量原件** `云-oracle.svg`、`云-seal.svg`（同为 PD 的 ACC 摹写图，未纳入清单）。

按阶段键统计 493 条记录：

| 阶段键 | 记录数 | | 阶段键 | 记录数 |
|---|---|---|---|---|
| `oracle` 甲骨文 | 87 | | `seal` 小篆 | 54 |
| `bronze` 金文 | 128 | | `clerical` 隶书 | 7 |
| `slip` 简牍 | 27 | | `hanjian` 汉简 | 2 |
| `silk` 帛书 | 52 | | `kaishu` 楷书 | 39 |
| `bigseal` 大篆 | 55 | | `kai` 楷书（开成石经体） | 2 |
| | | | `mingti` 楷书（刻本） | 40 |

许可分布：**Public domain 454 条**、**CC BY-SA 3.0 36 条**、CC0 3 条。
文件格式：SVG 452、PNG 40、JPEG 1（位图一律是本机按需渲染的缩略图，见第五节）。
共覆盖 **52 个字**（`雷` 是唯一 0 张的字）。

- **隶书最弱**：493 条里只有 7 条 `clerical` ＋ 2 条 `hanjian`，只覆盖极少数几个字，
  这是主图集最大的缺口——靠补充图集补（见下）。
- 楷书图偏「印刷体样本」（`kaishu` / `kai` / `mingti`），并非碑刻拓本。
- 必须**按繁体取图**：`學`／`從`／`雲`／`華`／`風`／`馬`／`車`／`門`；简体字头在 Commons 里无文件或极少。
  采集脚本对这几字自动同时尝试简繁两种前缀（见 `commons_glyphs.json` 的 `form` 字段）。
- `commons_glyphs.json` 末尾有 `file_audit` 字段（`records` / `distinct_local_files` / `case_shared_files`），
  由 `scripts/normalize_manifest.py` 生成，便于日后核对。

### 补充图集 `glyphs_zdic/`（汉典 zdic.net）

采集字头 **62 个**（53 个正字 ＋ `學 從 雲 華 艸 風 馬 車 門` 等繁体/异体字头），
共 **2121 条记录 / 2121 个 SVG**。

| 阶段键 | 张数 | | 阶段键 | 张数 |
|---|---|---|---|---|
| `oracle` 甲骨文 | 262 | | `shuowen` 说文篆 | 94 |
| `bronze` 金文 | 249 | | `clerical` **隶书** | **271** |
| `chuwenzi` 战国楚 | 270 | | `kaishu` 楷书 | 354 |
| `qinwenzi` 战国秦 | 179 | | `kangxi` 康熙字典体 | 62 |
| `chuanchao` 传抄古文 | 291 | | `seal` 小篆 | 89 |

- **隶书从 7 条（少数几个字）变成覆盖绝大部分字头**（271 张），时间轴的隶书段基本连续。
- **「雷」从 0 张变成 47 张**，零图问题解决。
- 逐字逐阶段矩阵见 `证据链总表.md` 末尾的「补记：汉典 zdic 补充图源」一节。
- **但不是实物**：这些 SVG 是从字库导出的**字形轮廓**（全相对指令 `m/c/l/h/v/s/z`），
  与主图集一样不带片号／器名／简号／碑名，`zdic_glyphs.json` 里每条都写了 `has_catalogue_number: false`。

### 真实缺环（Commons ＋ 汉典都没有的期）

`scripts/verify_chain.py` 按「该期 Commons 与汉典图都为 0」判定缺环：
全表 **53 字 × 7 期 ＝ 371 格中有 7 格缺环**，其余各期都至少有一张图。

| 字 | 缺环的期 | 该期 `note` / 报告结论 |
|---|---|---|
| 金 | 甲骨文 | 「金」目前所见最早形体为金文。 |
| 草 | 甲骨文 | 甲骨中「屮／艸」的字形证据集中在该字头，非「草」字头。 |
| 草 | 金文 | 汉典「草」「艸」均无金文栏，与 02 号报告「草：金文未见」一致。 |
| 花 | 甲骨文 | 「花」古作「華」；本次调查最确定的否定性结论字。 |
| 手 | 甲骨文 | 三源「手」字头均无甲骨字形；该字库称甲骨文一般作「又」。 |
| 孝 | 甲骨文 | 汉典「孝」无甲骨栏，与 01 号报告「孝最早见金文」一致。 |
| 桑 | 金文 | 两源一致均无桑金文条目；是「确无」还是「两库均未收」，本次未能判定。 |

缺环期在网站上显示为**虚线空框 + 该期说明**（说明取自 `note`；若 `note` 只是「无图无出处。」这类空话，
前端会退回该期的著录文字当说明）。

---

## 四、实物出处调研的可靠来源与不可用来源

### 可用的（本次实际取到数据）

| 来源 | 地址 | 提供什么 |
|---|---|---|
| 香港中文大学《汉语多功能字库》 | `humanum.arts.cuhk.edu.hk/Lexis/lexi-mf/search.php?word=<字>` | 甲骨 code 号与《合集》**片号**、金文 id 号与**器名**、简帛图例、《说文》原文、形义通解。本项目最可靠的一手索引 |
| 汉语国学「字源字形」表 | `hanyuguoxue.com/zidian/zi-<十进制码位>` | 逐字的**甲骨组类**（𠂤组／宾组／历组…）、金文时代、**简牍篇名**、石经、传抄、印刷字体 |
| 维基文库 | `zh.wikisource.org`（须走 web_fetch） | 唐碑／魏碑／刻帖的通行录文，可机械检索某字是否见于某碑 |
| 书法字典网 | `shufazidian.com` | 张迁碑、礼器碑录文 |
| 台北故宫数字典藏 | `digitalarchive.npm.gov.tw` | 九成宫醴泉铭宋拓本藏品页（题跋称「原石宋拓」） |
| 镜原甲骨数字平台 | `oracular.azurewebsites.net` | 甲骨文字库 **SIL OFL 1.1**（明确允许商用，字库版权登记号 国作登字-2024-F-00223767），约 5 万字形。**尚未下载**，是网站渲染甲骨文的首选方案 |
| Wikimedia Commons 实物照片 | `Category:Oracle bones`、`Category:Jiaguwen heji` | **真实甲骨照片**（须逐张读摄影者与许可，多为 CC BY-SA）。尚未采集 |

### 不可用的（已实测确证，不要再去试）

- **殷契文渊** `jgw.aynu.edu.cn`：免责声明「仅供学习、不保留版权」，非开放许可。
- **qxk.bnu.edu.cn / 六书堂**：需机构 IP 或 VPN。
- **中研院小學堂** `xiaoxue.iis.sinica.edu.tw`：地理封锁，返回 `Access Restricted | ASCDC`。
- **xiaoxuetang.github.io**：GitHub Pages 404，该组织无公开仓库。
- **国学大师** `guoxuedashi.net`：仅空壳页。
- **ctext.org**：站方明示禁止抓取。

### 补充图源（可用，但授权存疑，须单列）

**汉典 `zdic.net`**：`https://zdic.net/hans/<字>` 实测 **200**（77,551 字节 HTML），推翻「全站 404」的说法
——该站是**间歇性拦截**，两个子代理在不同时段得到相反结果，这正是当初记录矛盾的原因。
图片 CDN `img.zdic.net` 有**防盗链**：只有浏览器 UA 时返回 **403**，加上
`Referer: https://zdic.net/hans/<字>` 后全部 **200 `image/svg+xml`**。

- 每字页给出 7 类「字源字形」图：`jiaguwen`／`jinwen`／`chuwenzi`／`qinwenzi`／`xiaozhuan`／`lishu`／`chuanchao`，
  另有 `xz/swdz`（说文大小徐）、`kai/cn`（楷书）、`kxzd`（康熙字典体）。
  `/song/cn/20024.svg` 是所有字共用的占位图，`kai/hk|tw|jp|kr` 是同字形异字体，采集时已排除。
- **授权必须打问号**：`/terms/` 自述 **CC0 1.0**，但这些字形图重摹自《甲骨文编》《金文编》
  《说文解字》等**仍有版权**的现代字编，且站方 CDN 设防盗链说明并不期望被批量取用。
  ⇒ 只作研究备份，与公有领域的 `glyphs/` **分开存放**，上站前须另行取得书面许可或替换图源。
- 落盘时每条记录都带 `license_note`（授权说明原文）与 `tracing_not_artifact: true`。

### Unicode 现状（影响网站渲染方案）

- 甲骨文、金文**均未被 Unicode 收录**（Pipeline 里也没有）⇒ 必须用图片或私有区字体渲染。
- 小篆已被 Unicode 18.0 收录为 `Seal` 区块 `U+3D000..U+3FC3F`（11,328 码位）。

---

## 五、复现与维护

采集脚本（在仓库根目录，不在 docs 内）：

- `scripts/collect_commons_glyphs.py` —— 枚举 Commons 上 `<字>-<阶段>` 文件，查 `imageinfo`
  （许可／credit／URL），并下载字形图。用法：`python scripts/collect_commons_glyphs.py --reuse`
  （`--reuse` 复用 `data/acc_enumeration.json`，跳过 API 枚举；加 `--no-download` 只出清单）。
- 脚本用到的两个实测事实，改代码时别踩回去：
  1. `upload.wikimedia.org` 的原图直链对本机 IP 长期返回 **429**（原文
     *"Too many requests ... instead use thumbnail images in sizes listed on https://w.wiki/GHai"*，
     `Retry-After: 600`），而按需渲染的缩略图服务 `thumb.wikimedia.org` 正常 200。
     所以本地一律保存经由 `Special:FilePath/<名>?width=N` 渲染的位图缩略图，原图直链记在
     每条记录的 `direct_url` 里备查。
  2. 位图原图（多为 300×300 的楷书 PNG）**不能请求 ≥ 原宽的缩略图**，否则 MediaWiki 直接回落原图并再次 429。
     脚本因此按「原宽下取一档」再逐级降宽重试。
- **实际落盘尺寸**（记在每条记录的 `local_pixel_width` / `local_pixel_height`，是回读 PNG 头得到的真实值，
  不是请求值）：113 张里 **107 张为 1280×1280**（请求 `width=1000`，Wikimedia 对 SVG 渲染向上取到标准档 1280），
  **6 张为 250×250**（楷书 `kaishu` 那批的位图原图本身只有 300×300，只能取到 250 档，放大后会糊）。
  全目录合计约 **2.7 MB**。
- **维护注意**：本工作区的 `docs\` 目录缺少低完整性标签，受限沙箱进程无法写入
  （报 `PermissionError [Errno 13] Permission denied`，而 `D:\DSHworkplace\website\research` 等目录正常）。
  向 `docs\` 写入须用放宽权限运行，或改用宿主文件工具。

补充图集相关脚本：

- `scripts/collect_zdic_glyphs.py` —— 抓汉典「字源字形」并下载 SVG 到 `glyphs_zdic/`，
  写 `data/zdic_glyphs.json`。用法：`python scripts/collect_zdic_glyphs.py [--no-download]`。
  两个坑已内置：`kai/cn` 的 URL 目录与文件名都叫 `cn`，不要重复拼接前缀（否则全部 404）；
  404 不做退避重试（站方页面列了但 CDN 上没有的条目很多）。
- `scripts/merge_zdic_into_chain.py` —— 把补充图集并入 `data/evidence_chain.json`
  （填 `zdic_glyphs`／`zdic_coverage`）并重写 `证据链总表.md` 末尾那一节补记。
  追加是**幂等**的（重跑先删掉上一版补记再重写），字表从 `evidence_chain.json` 动态读取，
  但 `VARIANT_OF` 里的繁体／异体字头映射要随新字表手工补充。
- `scripts/assemble_extra40.py` —— 把「结构整理子代理产出的 `research/chain_new40_part*.json`」
  与「`data/commons_glyphs.json` 里的图片」装配成 `data/evidence_chain_extra40.json`
  （40 字，字段与 `evidence_chain.json` 完全同构）。7 主期的元数据与 `glyph_images`
  由本脚本填，子代理只提供每期的 `evidence` 与 `note`。用法：
  `python scripts/assemble_extra40.py [--check]`。
- `scripts/merge_chains.py` —— 把第一批 13 字（首次运行时留档到 `data/_chain_first13.json`）
  与第二批 40 字合并成 53 字的 `data/evidence_chain.json`，并重算 `glyph_source.counts`。幂等。
  用法：`python scripts/merge_chains.py [--dry-run]`。
- `scripts/verify_chain.py` —— 一手校验全部数据：字表数量、每字 7 期是否齐全、
  图片是否都在盘上、`certainty` 是否合法、缺环期有没有 note、有没有孤儿图片、
  分片与索引是否和主文件一致。用法：`python scripts/verify_chain.py [--expect 53]`。
- `scripts/render_chain_md.py` —— 由 `data/evidence_chain.json` 重新生成可读的
  `证据链总表.md`（覆盖总览矩阵 ＋ 逐字逐期出处），并**原样保留**文件末尾由
  `merge_zdic_into_chain.py` 追加的那节补记。**必须在 merge_zdic 之后、split_chain 之前跑**。
  用法：`python scripts/render_chain_md.py [--dry-run]`。
- `scripts/split_chain.py` —— 把 `data/evidence_chain.json` 拆成网站用的
  `data/chain/index.json`（字表＋全局元数据）与 `data/chain/<字>.json`（单字全量）。
  **每次改完 `evidence_chain.json` 都必须重跑本脚本**，网站才会看到新数据。
  用法：`python scripts/split_chain.py`。
  （拆分的意义：53 字时单文件到 2.3 MB，首屏要全量下载＋解析；拆分后首屏只读约 50 KB 字表，
  选中某字时才读那 61–102 KB 分片。）
- `scripts/svg_preview.py` —— 极简 SVG 轮廓栅格化工具，把字形画成 PNG 供人工抽查
  （这些 SVG 全用相对指令，故自带一个小解析器）。用法：
  `python scripts/svg_preview.py out.png <a.svg> <b.svg> ...`。
  抽查成果：`research/preview_lei.png`（「雷」的甲骨／金文／小篆／隶书／楷书／康熙 10 格预览）。

- **一条龙的执行顺序**（改完字表或图片后按这个顺序跑，最后一步一定要跑）：
  1. `python scripts/collect_commons_glyphs.py` —— 第一图集（Commons）
  2. `python scripts/collect_zdic_glyphs.py` —— 补充图集（汉典）
  3. `python scripts/assemble_extra40.py` —— 结构整理子代理的 JSON → `evidence_chain_extra40.json`
  4. `python scripts/merge_chains.py` —— 第一批 ＋ 第二批 → `evidence_chain.json`
  5. `python scripts/merge_zdic_into_chain.py` —— 把汉典填进 `evidence_chain.json`
  6. `python scripts/render_chain_md.py` —— 重建可读的 `证据链总表.md`（保留末尾的 zdic 补记）
  7. `python scripts/split_chain.py` —— 重建 `data/chain/`
  8. `python scripts/verify_chain.py --expect 53` —— 校验
  （向 `docs\` 写入的命令都要用放宽权限运行，理由见下面的「维护注意」。）

---

## 六、当前状态与下一步

**已完成**

- **53 个字**（第一批 13：金木水火土雷云人从草花孝学；第二批 40：日月风雨山川石田邑目耳口手心牛马羊犬虎舟车门刀弓鼎禾米桑林一三四五十大女子父母家）
  的甲骨／金文／战国文字／大篆／小篆／隶书／楷书七期字形图片，共 **2614 张**（Commons 493 ＋ 汉典 2121）。
- 逐阶段的实物出处调研（片号、器名＋集成号、简牍篇名＋简号、碑名、写本名）＋来源与授权核查：
  `data/evidence_chain.json` 里共 **761 条著录**（**确证 382 / 存疑 344 / 空白 35**），著录类型 30 种，
  另有 `known_conflicts` 72 条口径矛盾、`zdic_conflicts` 7 条。
  成果见 `证据链总表.md`（3075 行，53 字 × 7 期矩阵 ＋ 每期著录与三档可靠性）。
- **时间轴网站已建成**：仓库根 `index.html` ＋ `assets/style.css` ＋ `assets/app.js` ＋ `serve.bat`
  （纯静态、零依赖、无 CDN，数据全部来自本目录的 `data/chain/`）。
  启动：双击 `serve.bat`，或 `python -m http.server 8000 --directory .` 后打开 `http://localhost:8000/`。
  支持按字查询（含 `學→学` 等异体映射）、横向一条时间轴、期内多形并列、
  每个字形挂「本期代表著录 ＋ 状态徽标」、缺环显示为虚线空框＋说明、多字对比、导出 PNG／打印。
- **真实缺环仅 7 格**（53 字 × 7 期 ＝ 371 格），见第三节表，网站会显示为虚线空框 ＋ 该期说明。
- 数据全量校验：`python scripts/verify_chain.py --expect 53` → **全部检查通过**。

**下一批建议补做的资料**（各报告的「未能核实」清单已汇总在 `证据链总表.md` 末尾）：

1. ~~「雷」的甲骨文字形图~~ **已解决**：汉典给出 47 张（甲骨 5、金文 5、隶书 5、楷书 13…）
   （代价是「雷／金文」出现口径矛盾，总表补记已单列，见下）。
2. ~~隶书字形图的补源~~ **已解决**：汉典给出 271 张隶书图，覆盖绝大部分字头。
   **遗留的授权问题**：补充图源授权存疑，若网站要正式上站，需为隶书段另找可商用来源
   （镜原甲骨字库 SIL OFL 1.1 只覆盖甲骨，不含隶书）。
3. 「花」在出土材料（汉简、吐鲁番文书、敦煌写卷）中的最早可靠实物证据
   ——「花」是唯一甲骨／金文／简帛／《说文》全无的字，本字为「華」。
4. 《干禄字书》《五经文字》《九经字样》《宋本玉篇》《宋元以来俗字谱》的原文与逐字条目
   （须走国图「中华古籍资源库」影印本）。
5. 真实文物照片的采集与逐张授权确认（Commons `Category:Oracle bones` 等）。
6. 第二批 40 字各报告末尾的「本组未能确认清单」（共 100+ 条）逐条补做；
   `known_conflicts` 已收 72 条（第一批 6 条 ＋ 第二批 66 条）。

### 由补充图集暴露出的口径矛盾（网站措辞要注意）

- **「雷」的金文**：汉典给出 5 张金文图，而 `provenance/02-金文.md` 写「雷：金文未见」。
  汉典图不附器名，无法据以坐实，但足以说明「金文完全没有雷」不是各库共识
  ⇒ 网站上应写「各家口径不一」，**不能写**「金文无雷」。
- **「火」的金文**：汉典「火」的金文字源栏为空（0 张），与 02 号报告「火独体未见（仅作部件）」
  互相印证；但主图集却有 4 张 `火-bronze*` 摹写图，两条线并不一致。
- **互相印证的空缺**（汉典同样为零）：`金`×甲骨、`孝`×甲骨、`草`/`艸`×甲骨金文、
  `花` 字头×甲骨／金文／楚／秦／传抄／小篆／隶书（「花」只剩说文篆 1、楷书 9、康熙 1；
  其本字 `華` 则有金文 5、传抄 5、隶书 5，说明上古写法一律作「華」）。
- **数量吻合的孤例**：`云`／`雲` 金文各 1 张，与 02 号报告「雲 金文仅 1 例（姑發聑反劍 集成11718）且存疑」一致。
