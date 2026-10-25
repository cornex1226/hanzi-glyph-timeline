/* 搜索框（拼音提示 / 未收录内联提示）与页脚来源名的自动化验收。
   用 CDP 驱动 headless Edge，逐步注入输入并读回 DOM 指标。
   用法：node scripts/cdp_search_test.mjs http://127.0.0.1:8000/ out.png                       */
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname, resolve } from 'node:path';

const URL = process.argv[2] || 'http://127.0.0.1:8000/';
const OUT = process.argv[3] ? resolve(process.argv[3]) : null;
const PORT = 9231;
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';

const profile = join(tmpdir(), 'dsh_cdp_' + Date.now());
mkdirSync(profile, { recursive: true });

const sleep = ms => new Promise(r => setTimeout(r, ms));

const child = spawn(EDGE, [
  '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
  '--remote-debugging-port=' + PORT,
  '--user-data-dir=' + profile,
  '--window-size=1694,1200',
  'about:blank'
], { stdio: 'ignore' });

async function getTarget(){
  for (let i = 0; i < 60; i++){
    try {
      const r = await fetch('http://127.0.0.1:' + PORT + '/json/list');
      const list = await r.json();
      const page = list.find(t => t.type === 'page' && t.webSocketDebuggerUrl);
      if (page) return page.webSocketDebuggerUrl;
    } catch (e) { /* not up yet */ }
    await sleep(200);
  }
  throw new Error('CDP 没起来');
}

const ws = new WebSocket(await getTarget());
await new Promise((ok, bad) => { ws.onopen = ok; ws.onerror = bad; });

let seq = 0;
const pending = new Map();
ws.onmessage = msg => {
  const m = JSON.parse(msg.data);
  if (m.id && pending.has(m.id)){ pending.get(m.id)(m); pending.delete(m.id); }
};
function send(method, params){
  const id = ++seq;
  return new Promise((ok, bad) => {
    pending.set(id, m => m.error ? bad(new Error(method + ': ' + JSON.stringify(m.error))) : ok(m.result));
    ws.send(JSON.stringify({ id, method, params: params || {} }));
    setTimeout(() => { if (pending.has(id)){ pending.delete(id); bad(new Error(method + ' 超时')); } }, 30000);
  });
}
async function ev(expr){
  const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error('页面报错: ' + JSON.stringify(r.exceptionDetails.exception && r.exceptionDetails.exception.description || r.exceptionDetails.text));
  return r.result.value;
}

await send('Page.enable');
await send('Runtime.enable');
await send('Page.navigate', { url: URL });

/* 等首屏卡片渲染出来 */
let cards = 0;
for (let i = 0; i < 100; i++){
  cards = await ev('document.querySelectorAll(".col .card").length').catch(() => 0);
  if (cards > 0) break;
  await sleep(200);
}
console.log('首屏卡片数 :', cards);

const typeIn = async v => {
  await ev(`(() => { const i = document.querySelector('#searchInput'); i.focus(); i.value = ${JSON.stringify(v)}; i.dispatchEvent(new Event('input', { bubbles: true })); return true; })()`);
  await sleep(420);
};
const readSug = `(() => {
  const b = document.querySelector('#sug'), h = document.querySelector('#searchHint');
  const items = b && !b.hidden ? [...b.querySelectorAll('.sug-i')].map(x => x.dataset.py) : [];
  return { sugOpen: !!(b && !b.hidden), items,
           head: b && !b.hidden ? (b.querySelector('.sh') || {}).innerText : '',
           hintOpen: !!(h && !h.hidden), hint: h && !h.hidden ? h.innerText.replace(/\\n/g, ' / ') : '',
           toastOpen: !document.querySelector('#toast').hidden };
})()`;

/* 先在「金文」期开一张卡片：抽屉里的来源应是站名，且实物对照要带「并非该字在这件器物上的局部」 */
await sleep(1200);
await ev(`(() => { const c = document.querySelectorAll('.col:nth-child(2) .card')[0]; if (c) c.click(); return !!c; })()`);
await sleep(1100);
const drawer = await ev(`(() => {
  const d = document.querySelector('#drawer');
  const t = d ? d.innerText : '';
  return { len: t.length, srcLine: (t.match(/来源：[^\\n]+/) || [''])[0],
           caveat: t.includes('并非该字在这件器物上的局部'),
           artBlocks: document.querySelectorAll('#drawer .art').length };
})()`);
console.log('抽屉(木·金文) →', JSON.stringify(drawer));
await ev(`(() => { const b = document.querySelector('#drawer [data-act="close"]'); if (b) b.click(); return true; })()`);
await sleep(500);

await typeIn('mu');
console.log('输入 mu   →', JSON.stringify(await ev(readSug), null, 0));

if (OUT){
  const shot = await send('Page.captureScreenshot', { format: 'png' });
  mkdirSync(dirname(OUT), { recursive: true });
  writeFileSync(OUT, Buffer.from(shot.data, 'base64'));
  console.log('[截图]', OUT);
}

await typeIn('xue');
console.log('输入 xue  →', JSON.stringify(await ev(readSug), null, 0));

await typeIn('zzz');
console.log('输入 zzz  →', JSON.stringify(await ev(readSug), null, 0));

await typeIn('骉');
console.log('输入 骉   →', JSON.stringify(await ev(readSug), null, 0));

/* 提交未收录的字：必须给内联提示、且不弹黑框 */
await ev(`(() => { document.querySelector('#toast').hidden = true; const f = document.querySelector('#searchForm'); f.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); return true; })()`);
await sleep(450);
console.log('提交 骉   →', JSON.stringify(await ev(readSug), null, 0));

await typeIn('木');
console.log('输入 木   →', JSON.stringify(await ev(readSug), null, 0));

/* 点拼音建议 → 应切到该字 */
await typeIn('lei');
const before = await ev('document.querySelector("#hero h1").innerText');
await ev(`(() => { const b = document.querySelector('#sug .sug-i'); if (b) b.click(); return true; })()`);
await sleep(1500);
const after = await ev('document.querySelector("#hero h1").innerText');
console.log('点建议      →', JSON.stringify({ before, after, inputCleared: (await ev('document.querySelector("#searchInput").value')) === '' }));

/* 页脚：正文里不应再出现内部文件名 */
const footer = await ev(`(() => {
  const t = document.querySelector('#footer').innerText;
  const bad = ['.md', 'docs/', '.json', '01-甲骨文', 'commons_glyphs', 'glyphs_zdic'].filter(k => t.includes(k));
  return { bad, hasSites: ['漢語多功能字庫', '汉语国学', '维基文库', 'Wikimedia Commons', '漢典'].filter(k => t.includes(k)),
           detailsCount: document.querySelectorAll('#footer details.ftech').length };
})()`);
console.log('页脚        →', JSON.stringify(footer));

ws.close();
child.kill();
process.exit(0);
