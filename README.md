# 汉字字形演变 · 证据链时间轴

输入一个字，按一条横向时间轴从甲骨文排到楷书：**53 字 × 7 期，2614 张字形图**，
每张字形对应「本期著录」（甲骨片号／青铜器名＋集成号／简号／碑名／《说文》卷次），
某个时代查不到任何字形时，该期显示为**缺环**并写明原因。

## 本地运行

**不要双击 `index.html`** —— 浏览器会以 `file://` 打开并拦掉 `fetch` 本地 JSON，必须走 HTTP。

| 方式 | 操作 |
|---|---|
| 双击（推荐） | 双击 `serve.bat` |
| PowerShell | `powershell -NoProfile -ExecutionPolicy Bypass -File .\serve.ps1` |
| 任意终端 | `python -m http.server 8000 --bind 127.0.0.1` |

启动后地址一般是 <http://127.0.0.1:8000/>。

`serve.bat` 现在会：找 Python 3 → 从 8000 起挑一个没被占用的端口 → **等端口真的能连上了再打开浏览器**
（旧版本先开浏览器，必然先白屏一次，看起来像「跑不起来」）→ 保持窗口显示访问日志，关窗口即停。
自动验证时可设 `HANZI_NO_BROWSER=1` 只起服务不开浏览器。

> 注意：`serve.ps1` 必须以 **UTF-8 with BOM** 保存，否则 Windows PowerShell 5.1 会按 ANSI 解码、中文注释变乱码；
> `serve.bat` 必须以 **CRLF** 保存，LF 换行会让 `cmd.exe` 把整个批处理切错、一行都执行不了。

## 目录

```
index.html            入口
assets/app.js         全部界面逻辑（时间轴 / 抽屉 / 多字对比 / 导出）
assets/style.css      样式
serve.bat, serve.ps1  本地预览启动器
docs/data/chain/      网站实际读取的数据：index.json（53 字表）+ <字>.json（分片）
docs/glyphs/          Wikimedia Commons 字形图（公有领域，摹写）
docs/glyphs_zdic/     汉典字形图（授权存疑，独立目录）
docs/artifacts/       实物照片/拓片（19 件青铜器·碑刻，27 张）
docs/data/artifacts.json  实物清单（逐张作者、许可、Commons 原始页面）
scripts/              采集、清洗、装配、校验、打包脚本
research/             调研报告与过程记录
docs/README.md        数据与来源的总说明
docs/证据链总表.md     53 字 × 各阶段「有图／出处／可靠性」总表
```

## 部署

```bash
python scripts/build_deploy_zip.py
```

生成 `dist/hanzi-glyph-timeline-deploy.zip`：只含运行期文件（`index.html`、`assets/`、`docs/data/chain/`、
`docs/glyphs*/`、`docs/data/artifacts.json`、`docs/artifacts/`），不含 `.git`、`scripts/`、`research/`、
开发文档与上游大 JSON。解压后把 `index.html`、`assets/`、`docs/` 原样放进任意静态托管根目录即可。

## 数据约定（重要）

- 站内字形图**全部是依《說文解字》（徐鉉本）、《六書通》、《金文編》、《續甲骨文編》等字编重绘的摹写**，
  不是文物照片、拓片或摹本原件，本身不带片号／器名。
- `docs/artifacts/` 里的实物照片是**另外一回事**：只作为「这个字确实出现在这件东西上」的旁证，
  不是摹写图的底本，界面上也写明了这一点。
- 汉典 zdic 图源**授权存疑**（该站条款自述 CC0，但字形图重摹自仍有版权的现代字编），故独立目录、单独角标。
- 本项目为个人学习、教学与研究用途的非商业项目；详见站内页脚免责声明与 `docs/README.md`。
