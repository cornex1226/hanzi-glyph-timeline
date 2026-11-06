// 用 CDP 驱动 headless Edge：点开一张字形卡片，验证抽屉（实物对照 / 折叠的技术信息）
// 与页脚免责声明，并截图。
//
// 注意两个坑（都已绕开）：
//   1) 不要用 --virtual-time-budget：虚拟时间预算耗尽后页面里的 setTimeout 不再前进，
//      Runtime.evaluate 里带 await 的表达式会永久挂住。
//   2) 所有 CDP 调用都加超时，任何一步卡住都能干净报错退出。
//
// 用法：
//   node scripts/cdp_shot.mjs <url> <out.png> [clickSelector] [waitMs]

import { spawn } from "node:child_process";
import { mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const EDGE = "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const url = process.argv[2] || "http://127.0.0.1:8000/";
const out = process.argv[3] || "research/preview_drawer.png";
const clickSel = process.argv[4] || "";
const waitMs = Number(process.argv[5] || 2000);
const PORT = 9400 + Math.floor(Math.random() * 300);

const profile = mkdtempSync(join(tmpdir(), "edgecdp-"));
const edge = spawn(EDGE, [
  "--headless=new", "--disable-gpu", "--hide-scrollbars",
  "--remote-debugging-port=" + PORT,
  "--user-data-dir=" + profile,
  "--window-size=1500,1700",
  "--no-first-run", "--no-default-browser-check",
  url,
], { stdio: "ignore" });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function withTimeout(p, ms, tag) {
  return Promise.race([
    p,
    new Promise((_, rej) => setTimeout(() => rej(new Error("超时: " + tag)), ms)),
  ]);
}

async function getTarget() {
  for (let i = 0; i < 80; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${PORT}/json/list`);
      const list = await r.json();
      const page = list.find((t) => t.type === "page" && t.webSocketDebuggerUrl);
      if (page) return page.webSocketDebuggerUrl;
    } catch { /* 端口还没起来 */ }
    await sleep(250);
  }
  throw new Error("找不到 CDP page target");
}

function connect(wsUrl) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(wsUrl);
    let id = 0;
    const pending = new Map();
    ws.onopen = () => resolve({
      send(method, params) {
        const mid = ++id;
        ws.send(JSON.stringify({ id: mid, method, params: params || {} }));
        return withTimeout(new Promise((res, rej) => pending.set(mid, { res, rej })), 20000, method);
      },
      close() { try { ws.close(); } catch {} },
    });
    ws.onerror = () => reject(new Error("WebSocket 连接失败"));
    ws.onmessage = (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id && pending.has(m.id)) {
        const p = pending.get(m.id);
        pending.delete(m.id);
        m.error ? p.rej(new Error(JSON.stringify(m.error))) : p.res(m.result);
      }
    };
  });
}

const evalJs = async (cdp, expr) => {
  const r = await cdp.send("Runtime.evaluate", { expression: expr, returnByValue: true });
  if (r.exceptionDetails) throw new Error("页面异常: " + JSON.stringify(r.exceptionDetails.text || ""));
  return r.result && r.result.value;
};

const METRICS = `(() => {
  const r = {};
  r.h1 = (document.querySelector('h1')||{}).textContent || '';
  r.axisNodes = document.querySelectorAll('.axis .node').length;
  r.chips = document.querySelectorAll('#chips .chip').length;
  r.placeholder = (document.getElementById('searchInput')||{}).placeholder || '';
  r.hasFooterLegal = !!document.querySelector('.footer-legal');
  r.footerLegalItems = document.querySelectorAll('.footer-legal li').length;
  r.provCells = document.querySelectorAll('.card .prov .pvt').length;
  r.artBadges = document.querySelectorAll('.card .artbadge').length;
  const d = document.getElementById('drawer');
  r.drawerVisible = !!(d && d.className.indexOf('open') >= 0);
  r.drawerLen = (d && d.innerHTML || '').length;
  r.artBlocks = document.querySelectorAll('#drawer .art').length;
  r.artImgs = document.querySelectorAll('#drawer .art-f img').length;
  r.artImgsOk = Array.from(document.querySelectorAll('#drawer .art-f img'))
      .filter(i => i.complete && i.naturalWidth > 0).length;
  r.artCaption = (document.querySelector('#drawer .art-f figcaption')||{}).textContent || '';
  const tech = document.querySelector('#drawer details.dsec.tech');
  r.techExists = !!tech;
  r.techClosed = tech ? !tech.hasAttribute('open') : null;
  r.techHasLocalPath = tech ? tech.innerHTML.indexOf('本地路径') >= 0 : null;
  r.techHasCat = tech ? tech.innerHTML.indexOf('图片分类') >= 0 : null;
  r.techHasRawDoc = tech ? tech.innerHTML.indexOf('原始文档') >= 0 : null;
  r.evBoxCount = document.querySelectorAll('.evbox').length;
  // 逐字字形图（CUHK）——替换整器照后新增的验收点
  r.cgBlocks = document.querySelectorAll('#drawer .cg-grid').length;
  r.cgItems = document.querySelectorAll('#drawer .cg-grid .cg').length;
  r.cgImgs = document.querySelectorAll('#drawer .cg-grid .cg img').length;
  r.cgImgsOk = Array.from(document.querySelectorAll('#drawer .cg-grid .cg img'))
      .filter(i => i.complete && i.naturalWidth > 0).length;
  r.cgCaptions = Array.from(document.querySelectorAll('#drawer .cg-grid .cg figcaption'))
      .slice(0, 4).map(e => e.textContent.trim().replace(/\s+/g, ' '));
  r.artBlocksGone = document.querySelectorAll('#drawer .art').length;
  // 口径矛盾：期底折叠块 + 卡片一句话提示
  r.confFold = document.querySelectorAll('.conf-fold').length;
  r.confOpen = document.querySelectorAll('.conf-fold[open]').length;
  r.confSummary = Array.from(document.querySelectorAll('.conf-fold > summary'))
      .slice(0, 3).map(e => e.textContent.trim());
  r.cwarn = document.querySelectorAll('.card .cwarn').length;
  r.cwarnText = (document.querySelector('.card .cwarn') || {}).textContent || '';
  // 「出处网站」标签是否替换掉了「来源：」
  r.siteLabel = document.querySelectorAll('.evbox .ee').length
      ? document.querySelector('.evbox .ee').textContent.slice(0, 14) : null;
  // 内部文件名是否泄漏到正文（应为 0）
  r.rawFileLeak = (document.body.innerText.match(/report_new40_\d+\.md|03-战国文字与小篆\.md|commons_glyphs\.json/g) || []).length;
  r.zzGone = (document.body.innerText.indexOf('本站不放整器照') >= 0) ? 1 : 0;
  const _h1 = (document.querySelector('h1') || {}).textContent || '';
  const _ch = (_h1.match(/[\u4e00-\u9fff]/) || [''])[0];
  r.confTotal = (typeof conflictsFor === 'function' && _ch) ? conflictsFor(_ch, []).length : -1;
  r.tlHasConf = (document.querySelector('#timeline').innerHTML.indexOf('conf-fold') >= 0) ? 1 : 0;
  try{
    var _b = document.querySelector('.inkline');
    if (_b){
      var _r = _b.getBoundingClientRect();
      var _i = _b.querySelector('img');
      var _cs = getComputedStyle(_b), _is = _i ? getComputedStyle(_i) : null;
      r.bandRect = [Math.round(_r.top), Math.round(_r.height), Math.round(_r.width)];
      r.bandStyle = [_cs.display, _cs.visibility, _cs.opacity, _cs.position, _cs.zIndex].join('|');
      r.bandImgStyle = _is ? [_is.display, _is.opacity, _is.objectFit, _is.width, _is.height].join('|') : 'no-img';
      r.bandImgNatural = _i ? [_i.naturalWidth, _i.naturalHeight] : null;
    }
  }catch(e){ r.bandErr = String(e); }
  r.confLeft = document.querySelectorAll('.conf-left').length;
  var il = document.querySelector('.inkline');
  var ili = document.querySelector('#inklineImg');
  r.inklineShown = il ? !il.hidden : false;
  r.inklineSrc = ili ? (ili.getAttribute('src') || '') : '';
  r.inklineOk = ili ? (ili.complete && ili.naturalWidth > 0) : false;
  var wm = document.querySelector('.hero-wm');
  r.wmSrc = wm ? (wm.getAttribute('src') || '') : '';
  r.wmOk = wm ? (wm.complete && wm.naturalWidth > 0) : false;
  r.eraNodes = Array.from(document.querySelectorAll('.axis .node'))
      .filter(function(e){ return !!e.style.getPropertyValue('--era'); }).length;
  r.eraCols = Array.from(document.querySelectorAll('.col'))
      .filter(function(e){ return !!e.style.getPropertyValue('--era'); }).length;
  r.bodyBg = getComputedStyle(document.body).backgroundImage.slice(0, 24);
  r.evTotal = document.querySelectorAll('.evbox').length;
  r.evOpen = document.querySelectorAll('.evbox[open]').length;
  r.evItems = document.querySelectorAll('.evbox .ei').length;
  r.evSummary = Array.from(document.querySelectorAll('.evbox > summary')).slice(0, 2)
      .map(e => e.textContent.replace(/\s+/g, ' ').trim());
  r.heroNote = Array.from(document.querySelectorAll('.hero-note')).map(e => e.textContent.trim()).join(' || ').slice(0, 160);
  return JSON.stringify(r);
})()`;

(async () => {
  let cdp;
  try {
    const wsUrl = await getTarget();
    cdp = await connect(wsUrl);
    await cdp.send("Page.enable");
    await cdp.send("Runtime.enable");

    // 等页面把卡片渲染出来（用真实时间轮询，不依赖页面定时器）
    let cards = 0;
    for (let i = 0; i < 60; i++) {
      try { cards = await evalJs(cdp, "document.querySelectorAll('.card').length"); } catch {}
      if (cards > 0) break;
      await sleep(400);
    }
    if (!cards) throw new Error("页面没有渲染出卡片（服务是否在跑？）");
    await sleep(waitMs);

    console.log("cards=" + cards);
    console.log("BEFORE " + await evalJs(cdp, METRICS));

    if (clickSel) {
      const ok = await evalJs(cdp,
        `(() => { const el = document.querySelector(${JSON.stringify(clickSel)}); if(!el) return false; el.click(); return true; })()`);
      console.log("clicked=" + ok);
      await sleep(2200);
      console.log("AFTER " + await evalJs(cdp, METRICS));
    }

    const shot = await cdp.send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true });
    writeFileSync(out, Buffer.from(shot.data, "base64"));
    console.log("[截图] " + out);
  } catch (e) {
    console.error("[失败] " + e.message);
    process.exitCode = 1;
  } finally {
    if (cdp) cdp.close();
    try { edge.kill(); } catch {}
    await sleep(500);
    try { rmSync(profile, { recursive: true, force: true }); } catch {}
  }
})();
