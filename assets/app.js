/* ==========================================================================
   汉字字形演变 · 证据链时间轴  ——  assets/app.js
   数据： docs/data/chain/index.json      字表 + 全局元数据（首屏只读这一个）
         docs/data/chain/<字>.json       单字全量（选中该字时才读）
   图片： docs/glyphs/**（Wikimedia Commons，公有领域摹写）
         docs/glyphs_zdic/**（汉典 zdic.net，授权存疑摹写）
   无依赖、无框架。
   ========================================================================== */
'use strict';

const INDEX_URL = 'docs/data/chain/index.json';
const charUrl  = c => 'docs/data/chain/' + encodeURIComponent(c) + '.json';

/* ---- 七主期 ← 16 个阶段键（子期标签取自数据里的 stage_order）；yr 只用于主轴年代标注 ---- */
const GROUPS = [
  { id:'oracle',    name:'甲骨文',   yr:'商 前1300–1046', era:'商代·甲骨刻辞',       keys:['oracle'] },
  { id:'bronze',    name:'金文',     yr:'商周 前1300–前300', era:'商周·青铜器铭文',   keys:['bronze'] },
  { id:'zhanguo',   name:'战国文字', yr:'战国 前475–前221', era:'战国秦汉简牍／帛书',  keys:['slip','silk','chuwenzi','qinwenzi'] },
  { id:'dazhuan',   name:'大篆',     yr:'春秋战国 前770–前221', era:'籀文／大篆',      keys:['bigseal','chuanchao'] },
  { id:'xiaozhuan', name:'小篆',     yr:'秦 前221–前206', era:'《说文解字》小篆',     keys:['seal','shuowen'] },
  { id:'lishu',     name:'隶书',     yr:'秦汉 前221–220', era:'秦汉隶书／汉简',       keys:['clerical','hanjian'] },
  { id:'kaishu',    name:'楷书',     yr:'魏晋以后 220–', era:'魏晋以后楷书',         keys:['kaishu','kai','mingti','kangxi'] }
];
const GROUP_OF_KEY = {};
GROUPS.forEach(g => g.keys.forEach(k => { GROUP_OF_KEY[k] = g.id; }));

/* ---- 时代色：只用于轴线路、节点圈、列头与卡片顶边这几条细线上，正文一律不动。
   取色思路是矿物／材质：卜骨赭、铜锈绿、朱砂、陶褐、石青、简牍黄、松烟。 ---- */
const ERA = {
  oracle:    [168, 132,  90],
  bronze:    [125, 143, 121],
  zhanguo:   [171,  98,  73],
  dazhuan:   [155, 123,  82],
  xiaozhuan: [108, 132, 150],
  lishu:     [168, 137,  92],
  kaishu:    [ 74,  74,  72]
};
function eraHex(rgb){ return '#' + rgb.map(v => v.toString(16).padStart(2, '0')).join(''); }
function eraStyle(gid){
  const c = ERA[gid];
  if (!c) return '';
  return ' style="--era:' + eraHex(c) + ';--era-soft:rgba(' + c.join(',') + ',.34)"';
}

/* 繁体 / 异体字头 → 本数据集里的简体键 */
const ALIASES = {
  '學':'学','斅':'学','從':'从','𨑢':'从','華':'花','雲':'云','艸':'草','靁':'雷','𦷣':'草'
};

/* ---- 拼音 → 同音字（只收本站已收录的字；表由 scripts/build_pinyin.py 从 Unihan 生成） ---- */
const PY_URL = 'docs/data/pinyin.json';
const PY = { ready:false, pending:null, syl:{} };
const SUG = { items:[], active:-1 };

/* ---- 内部文件 → 出处网站名。页面上只显示站名；原始文件名收进折叠的「技术核验信息」。 ---- */
const SOURCE_SITES = [
  [/01-甲骨文\.md|02-金文\.md|03-战国文字与小篆\.md/i, ['漢語多功能字庫（香港中文大學）']],
  [/04-隶书与楷书\.md/i, ['漢語多功能字庫（香港中文大學）', '汉语国学', '维基文库']],
  [/附录-汉语国学字源载体清单\.md/i, ['汉语国学']],
  [/附录-唐代碑刻逐字核实\.md/i, ['维基文库']],
  [/05-图片资源与授权调研\.md/i, ['Wikimedia Commons']],
  [/commons_glyphs\.json|commons_inventory\.json|commons_files_raw\.json|acc_enumeration\.json/i, ['Wikimedia Commons']],
  [/zdic_glyphs\.json|glyphs_zdic/i, ['漢典 zdic.net']],
  [/chain_new40_part\d*\.json/i, ['漢語多功能字庫（香港中文大學）', '汉语国学']],
  /* 第二批 40 字的 8 份调研报告：底本仍是字库＋汉语国学，具体到哪一家看括号里的线索 */
  [/report_new40_\d+\.md/i, ['漢語多功能字庫（香港中文大學）', '汉语国学']]
];
/* 括号里的线索优先于文件名：它才说明这条著录实际出自哪家 */
const SITE_HINT = [
  [/汉典|漢典/, '漢典 zdic.net'],
  [/康熙/, '漢典 zdic.net'],
  [/汉语国学|漢語國學/, '汉语国学'],
  [/维基文库|維基文庫/, '维基文库'],
  [/CUHK|字库|字庫|形義通解|形义通解/, '漢語多功能字庫（香港中文大學）']
];
/* 把 "03-战国文字与小篆.md；04-隶书与楷书.md" 这类内部值翻成 "漢語多功能字庫 · 汉语国学 · 维基文库" */
function siteNames(raw){
  const parts = String(raw || '').split(/[;；、]/).map(s => s.trim()).filter(Boolean);
  const out = [];
  const push = s => { if (s && out.indexOf(s) < 0) out.push(s); };
  parts.forEach(p => {
    /* 1) 括号里的线索 */
    const hint = p.match(/（([^）]*)）/);
    if (hint){
      const hits = [];
      SITE_HINT.forEach(([re, nm]) => { if (re.test(hint[1]) && hits.indexOf(nm) < 0) hits.push(nm); });
      if (hits.length){ hits.forEach(push); return; }
    }
    /* 2) 文件名映射 */
    const clean = p.replace(/（[^）]*）/g, '').trim();
    for (let i = 0; i < SOURCE_SITES.length; i++){
      if (SOURCE_SITES[i][0].test(clean)){ SOURCE_SITES[i][1].forEach(push); return; }
    }
    /* 3) 兜底：绝不把内部文件名吐给读者 */
    if (/[\/\\]|\.(json|md|py|txt|xml|html?)$/i.test(clean)){ push('本站整理'); return; }
    push(clean || '本站整理');
  });
  return out.length ? out.join(' · ') : '—';
}

const CERT_RANK = { '确证':3, '存疑':2, '空白':1 };
const ZDIC_CAT_LABEL = {};

let DATA = null;                       // docs/data/chain/index.json（字表 + 全局元数据）
const STAGE_INFO = {};                 // stage_key -> {stage, era, timeline_order}
const CHAR_INDEX = {};                 // char -> 已加载的单字全量对象
const CHAR_LOOKUP = new Set();         // 索引里有数据的字（不加载分片也能判存在）
const CHAR_PENDING = {};               // char -> Promise，避免同一字并发重复请求
const DUP_BY_FILE = {};                // local_file -> duplicate_files 条目

/* ---------------------------------------------- 逐字字形图（docs/data/cuhk_glyphs.json）
   每个字、每件实物一张 75×75 的图，图里只有这一个字，出处写在图下。
   与整器照的区别：整器照上有成百上千字，读者找不到目标字，所以不做整器照。 */
const CG = { ready:false, byChar:{} };      /* base 字 → { groupId: [逐字图, …] } */
const CG_URL = 'docs/data/cuhk_glyphs.json';
/* 素/漢簡、漢帛书归隶书期；其余简帛（上博/郭店/清华/包山…）归战国期 */
const CG_QINHAN = /睡虎地|馬王堆|马王堆|張家山|张家山|銀雀山|银雀山|居延|武威|臨沂|临沂|龍崗|龙岗|嶽麓|岳麓|關沮|关沮|里耶|放馬灘|放马滩|周家臺|周家台/;

/* CUHK 的阶段键 → 本站 7 主期之一 */
function cgGroup(rec){
  const st = rec.stage;
  if (st === 'oracle') return 'oracle';
  if (st === 'bronze') return 'bronze';
  if (st === 'seal')   return 'xiaozhuan';
  if (st === 'slip')   return CG_QINHAN.test(rec.caption || '') ? 'lishu' : 'zhanguo';
  if (st === 'other')  return 'zhanguo';    /* 古陶文、古玺：多为战国 */
  return null;
}
const PROV_ORDER = ['甲骨片号','青铜器名+集成号','碑名+录文','碑名','简号+篇名',
                    '简牍篇名+简号','简帛批次','出土实物','实物出处'];

/* 挑一条最能代表本期「实物」的著录：先看确证，再看是不是实物类 */
function pickProv(evidence){
  const list = evidence || [];
  if (!list.length) return null;
  const rank = e => {
    const c = e.certainty === '确证' ? 0 : (e.certainty === '存疑' ? 1 : 2);
    const ti = PROV_ORDER.indexOf(e.type || '');
    return c * 100 + (ti < 0 ? 50 : ti);
  };
  let best = list[0], bs = rank(best);
  for (const e of list){ const s = rank(e); if (s < bs){ best = e; bs = s; } }
  return best;
}

/* 本字在某一期、从实物上逐字切下来的字形图（不是整器照） */
function glyphsFor(groupId, ch){
  if (!CG.ready) return [];
  const recs = CG.byChar[ch] || [];
  return recs[groupId] || [];
}

function loadCuhk(){
  return fetch(CG_URL, { cache:'no-cache' })
    .then(r => (r.ok ? r.json() : null))
    .then(j => {
      if (!j || !Array.isArray(j.records)) return;
      const map = {};
      for (const r of j.records){
        const g = cgGroup(r);
        if (!g) continue;
        const base = r.base || r.char;
        if (!map[base]) map[base] = {};
        if (!map[base][g]) map[base][g] = [];
        map[base][g].push(Object.assign({ g: g }, r));
      }
      /* 同期内排序：拓片/简帛实拍在前，玺印次之，摹本最后 */
      const rank = r => (r.stage === 'bronze' || r.stage === 'slip') ? 0 : (r.stage === 'other' ? 1 : 2);
      for (const c in map) for (const g in map[c]) map[c][g].sort((a, b) => rank(a) - rank(b));
      CG.byChar = map;
      CG.ready = true;
    })
    .catch(() => { /* 没有逐字图也能正常用 */ });
}
const state = {
  char: '人',
  visible: new Set(GROUPS.map(g => g.id)),
  compare: false,
  compareChars: [],
  expanded: new Set(),
  chipsExpanded: false
};

/* ------------------------------------------------------------- 小工具 */
const $  = (s, r) => (r || document).querySelector(s);
const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));

function esc(s){
  return String(s == null ? '' : s)
    .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
    .replace(/"/g,'&quot;').replace(/'/g,'&#39;');
}
function subKeyOf(localFile){
  const parts = String(localFile || '').split('/');
  return parts.length >= 3 ? parts[2] : '';
}
function stageInfo(k){ return STAGE_INFO[k] || { stage:k, era:'', timeline_order:999 }; }
function normChar(raw){
  const t = String(raw || '').trim().replace(/\s+/g,'');
  if (!t) return '';
  const c = Array.from(t)[0];
  return ALIASES[c] || c;
}
function charObj(c){ return CHAR_INDEX[c] || null; }

/* ============================ 搜索框：拼音提示 / 未收录内联提示 ============================ */
function pyNorm(raw){
  return String(raw || '')
    .normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .toLowerCase().replace(/ü/g, 'v').replace(/[^a-z]/g, '');
}
function loadPinyin(){
  if (PY.ready) return Promise.resolve(PY);
  if (PY.pending) return PY.pending;
  PY.pending = fetch(PY_URL, { cache:'no-cache' })
    .then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .then(j => { PY.syl = j.syl || {}; PY.ready = true; return PY; })
    .catch(err => { PY.pending = null; console.warn('[拼音表读取失败]', err); return PY; });
  return PY.pending;
}
function hideSug(){
  const b = $('#sug');
  if (b){ b.hidden = true; b.innerHTML = ''; }
  SUG.items = []; SUG.active = -1;
}
function hideHint(){
  const h = $('#searchHint');
  if (h){ h.hidden = true; h.innerHTML = ''; }
}
function showHint(html){
  const h = $('#searchHint');
  hideSug();
  if (!h) return;
  h.innerHTML = html;
  h.hidden = false;
}
function allChipsHTML(){
  return '<div class="hi-chips">' + DATA.chars.map(c =>
    '<button type="button" data-jump="' + esc(c.char) + '">' + esc(c.char) + '</button>').join('') + '</div>';
}
function renderSug(key, list){
  const b = $('#sug');
  if (!b) return;
  const nBase = list.filter(e => e[3]).length;
  const head = list.length > 1 && nBase !== list.length
    ? '含 ' + (list.length - nBase) + ' 个异体／繁体字头'
    : '按 Enter 进入';
  b.innerHTML =
    '<div class="sh"><span>拼音 <b>' + esc(list[0][1]) + '</b>' +
      (pyNorm(list[0][1]) !== key ? '（' + esc(key) + '）' : '') +
      ' → ' + list.length + ' 个已收录字</span><span>↑↓ 选择 · ' + head + ' · Esc 关闭</span></div>' +
    '<div class="grid">' + list.map(e =>
      '<button type="button" class="sug-i" role="option" data-py="' + esc(e[0]) + '" data-mv="' + esc(e[2]) + '">' +
        '<b>' + esc(e[0]) + '</b><i>' + esc(e[1]) + '</i></button>').join('') + '</div>';
  b.hidden = false;
  SUG.items = list; SUG.active = -1;
}
function updateSearchUI(){
  const inp = $('#searchInput');
  if (!inp) return;
  const t = String(inp.value || '').trim();
  if (!t){ hideSug(); hideHint(); return; }

  /* 拉丁字母（可带声调符号）→ 当拼音处理 */
  if (/^[a-z\u00c0-\u024f\u0300-\u036f' ]+$/i.test(t)){
    const key = pyNorm(t);
    if (!key){ hideSug(); hideHint(); return; }
    if (!PY.ready){
      loadPinyin().then(() => { if (String(inp.value || '').trim() === t) updateSearchUI(); });
      return;
    }
    const list = PY.syl[key] || [];
    if (list.length){ renderSug(key, list); hideHint(); }
    else {
      showHint('没有找到拼音 <b>' + esc(t) + '</b> 对应的已收录字。<br>本站只收 ' + DATA.chars.length +
        ' 个字，可以试试：<b>jin</b> · <b>mu</b> · <b>shui</b> · <b>ren</b> · <b>xue</b>');
    }
    return;
  }

  /* 汉字 → 判断是否已收录 */
  const nc = normChar(t);
  if (CHAR_LOOKUP.has(nc)){
    showHint('<span class="ok">「' + esc(Array.from(t)[0]) + '」' + (nc !== Array.from(t)[0] ? '（' + esc(nc) + '）' : '') +
      '已收录</span>　按 Enter 查看');
  } else {
    showHint('「<b>' + esc(Array.from(t)[0]) + '</b>」尚未收录。<br>本站现收录 <b>' + DATA.chars.length +
      '</b> 个字，点选即可查看：' + allChipsHTML());
  }
}
function pickChar(ch){
  const nc = normChar(ch);
  const inp = $('#searchInput');
  if (inp) inp.value = '';
  hideSug(); hideHint();
  if (!CHAR_LOOKUP.has(nc)){ showHint('「' + esc(nc) + '」尚未收录。'); return; }
  if (inp) inp.blur();
  switchChar(nc);
}

/* 按需加载单字分片。同一个字的并发请求只发一次；失败不缓存失败态。 */
function ensureChar(c){
  if (CHAR_INDEX[c]) return Promise.resolve(CHAR_INDEX[c]);
  if (!CHAR_LOOKUP.has(c)) return Promise.resolve(null);
  if (CHAR_PENDING[c]) return CHAR_PENDING[c];
  CHAR_PENDING[c] = fetch(charUrl(c), { cache:'no-cache' })
    .then(res => { if (!res.ok) throw new Error('HTTP ' + res.status); return res.json(); })
    .then(json => {
      const one = (json.chars || [])[0];
      if (!one) throw new Error('分片里没有这个字');
      CHAR_INDEX[c] = one;
      // 分片自带全局元数据；索引若缺字段就用分片补齐（防以后加字段忘了同步）
      if (DATA){
        ['stage_order','certainty_levels','glyph_source','duplicate_files','known_conflicts',
         'zdic_conflicts','legacy_svg_files','legacy_svg_note','unverified_summary_sources',
         'zdic_source','generated_by','generated_from','companion_markdown','zdic_variant_map'
        ].forEach(k => { if (DATA[k] == null && json[k] != null) DATA[k] = json[k]; });
      }
      return one;
    })
    .catch(err => { delete CHAR_PENDING[c]; throw err; });
  return CHAR_PENDING[c];
}

let toastTimer = null;
function toast(msg){
  const el = $('#toast');
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, 2600);
}

/* 「无图。」这类不构成原因的空话：缺环时必须另找说明 */
const BOILER_NOTE = [
  /^无图[，,。]?$/, /^无图无出处[。]?$/, /^无出处[。]?$/,
  /^Commons\s*无[\s\S]{0,40}图。?$/,
  /^有《说文》著录但 Commons 无摹写图。?$/
];
function isBoilerNote(n){
  const t = String(n == null ? '' : n).trim();
  if (!t || t.length <= 3) return true;
  return BOILER_NOTE.some(r => r.test(t));
}

/* ------------------------------------------------- 数据装配：七主期模型 */
function buildModel(c){
  const zdicByKey = {};
  (c.zdic_glyphs || []).forEach(z => {
    (zdicByKey[z.stage_key] = zdicByKey[z.stage_key] || []).push(z);
  });

  const groups = GROUPS.map(g => {
    const inGroup = c.stages.filter(s => (s.stage_keys || [s.stage_key]).some(k => g.keys.includes(k)));

    const commons = [];
    inGroup.forEach(s => (s.glyph_images || []).forEach(im => {
      const sk = subKeyOf(im.local_file) || s.stage_key;
      commons.push(Object.assign({}, im, { stage_key:sk, kind:'commons' }));
    }));

    const zdic = [];
    g.keys.forEach(k => (zdicByKey[k] || []).forEach(z =>
      zdic.push(Object.assign({}, z, { kind:'zdic' }))));

    const evidence = [];
    inGroup.forEach(s => (s.evidence || []).forEach(e => evidence.push(e)));
    const rawNotes = inGroup.map(s => (s.note || '').trim()).filter(Boolean);
    const informative = rawNotes.filter(n => !isBoilerNote(n));
    const isGap = (commons.length + zdic.length) === 0;
    let notes = informative.length ? informative : rawNotes;
    /* 缺环但只有「无图。」这类空话时，退回该期的著录文字当说明——缺环必须给出原因 */
    if (isGap && !informative.length){
      const cites = evidence.map(e => (e.citation || '').trim()).filter(c => c && !isBoilerNote(c));
      if (cites.length) notes = cites.slice().sort((a,b) => b.length - a.length);
    }

    let cert = '';
    if (evidence.some(e => e.certainty === '确证')) cert = '确证';
    else if (evidence.some(e => e.certainty === '存疑')) cert = '存疑';
    else if (evidence.length) cert = '空白';

    /* 子期标签：按数据里的 timeline_order 排序 */
    const subKeys = [];
    commons.forEach(x => { if (!subKeys.includes(x.stage_key)) subKeys.push(x.stage_key); });
    zdic.forEach(x => { if (!subKeys.includes(x.stage_key)) subKeys.push(x.stage_key); });
    subKeys.sort((a,b) => (stageInfo(a).timeline_order || 999) - (stageInfo(b).timeline_order || 999));

    const subs = subKeys.map(k => {
      const cs = commons.filter(x => x.stage_key === k);
      const zs = zdic.filter(x => x.stage_key === k);
      return { key:k, label:stageInfo(k).stage, era:stageInfo(k).era, commons:cs, zdic:zs, items:cs.concat(zs) };
    });

    const imgCount = commons.length + zdic.length;
    const gap = imgCount === 0;
    return {
      id:g.id, name:g.name, era:g.era, keys:g.keys,
      commons, zdic, evidence, notes, cert, subs, imgCount, gap,
      certLabel: gap ? '缺环' : (cert || '—')
    };
  });

  const filled = groups.filter(g => !g.gap);
  return {
    char:c.char,
    variants:(c.variants || []).slice(),
    raw:c, groups,
    totalImgs: groups.reduce((n,g) => n + g.imgCount, 0),
    commonCnt: groups.reduce((n,g) => n + g.commons.length, 0),
    zdicCnt: groups.reduce((n,g) => n + g.zdic.length, 0),
    gapCount: groups.filter(g => g.gap).length,
    firstStage: filled.length ? filled[0] : null,
    firstCert: filled.length ? (filled[0].cert || '—') : '—',
    lastStage: filled.length ? filled[filled.length - 1] : null
  };
}

/* 与某字相关的口径矛盾 */
function conflictsFor(char, variants){
  const names = [char].concat(variants || []);
  const hit = [];
  (DATA.known_conflicts || []).forEach(k => {
    if (names.some(n => (k.topic || '').includes(n))) hit.push({ topic:k.topic, detail:k.detail, sources:k.sources });
  });
  (DATA.zdic_conflicts || []).forEach(k => {
    if (names.some(n => (k.topic || '').includes(n))) hit.push({ topic:k.topic, detail:k.note, sources:null });
  });
  return hit;
}

/* --------------------------------------------------------------- 渲染 */
/* 首屏水印：取这个字最早一期的一张摹写字形，压到极淡放在大字背后。
   用本字自己的字形而不是随机装饰 —— 换字时背景也跟着换，背景本身在讲故事。 */
function heroWatermark(model){
  for (const g of model.groups){
    const list = g.commons || [];
    const hit = list.find(x => x && x.local_file);
    if (hit) return hit.local_file;
  }
  return '';
}

function renderHero(model){
  const host = $('#hero');
  const c = model.raw;
  const gapped = model.groups.filter(g => g.gap);
  const first = model.firstStage;
  const variants = model.variants.filter(v => v !== model.char);

  const evTotal = model.groups.reduce((n,g) => n + g.evidence.length, 0);
  const certs = model.groups.filter(g => !g.gap).map(g => g.certLabel);
  const okCnt = certs.filter(x => x === '确证').length;

  const conflicts = conflictsFor(model.char, model.variants);

  const wm = heroWatermark(model);

  host.innerHTML =
    (wm ? '<img class="hero-wm" src="' + esc(wm) + '" alt="" aria-hidden="true">' : '') +
    '<div class="hero-main">' +
      '<div class="hero-glyph">' + esc(model.char) + '</div>' +
      '<div class="hero-meta">' +
        '<div class="hero-title">' +
          '<h1>' + esc(model.char) + '</h1>' +
          '<span class="pinyin">' + GROUPS.length + ' 期时间轴 · 共 ' + model.totalImgs + ' 张摹写字形</span>' +
        '</div>' +
        '<div class="hero-sub">' +
          '<span><span class="k">最早字形：</span>' + (first ? first.name + '（' + (first.cert || '—') + '）' : '无') + '</span>' +
          '<span><span class="k">最新字形：</span>' + (model.lastStage ? model.lastStage.name : '无') + '</span>' +
          '<span><span class="k">缺环期数：</span>' + model.gapCount + ' / ' + GROUPS.length + '</span>' +
        '</div>' +
        (variants.length
          ? '<div class="hero-variants"><span class="k" style="font-size:11.5px;color:var(--muted);align-self:center">数据集内异体／繁体字头：</span>' +
            variants.map(v => '<span class="v">' + esc(v) + '</span>').join('') + '</div>'
          : '') +
        '<div class="hero-stats">' +
          '<div class="st"><div class="n">' + model.commonCnt + '</div><div class="l">公有领域摹写</div></div>' +
          '<div class="st"><div class="n">' + model.zdicCnt + '</div><div class="l">汉典补充（授权存疑）</div></div>' +
          '<div class="st"><div class="n">' + evTotal + '</div><div class="l">实物著录条目</div></div>' +
          '<div class="st"><div class="n">' + okCnt + ' / ' + (GROUPS.length - model.gapCount) + '</div><div class="l">有图期中确证数</div></div>' +
        '</div>' +
        '<div class="hero-note">' +
          '所有字形图都是依《說文解字》《六書通》《金文编》《續甲骨文编》等字编<b>重绘的摹写</b>，' +
          '<b>不是文物照片或拓片</b>；图片本身不带片号／器名。实物出处挂在「期」一级，卡片上标注为「本期代表著录（非此图专属）」。' +
        '</div>' +
        (gapped.length
          ? '<div class="hero-note warn"><b>缺环：</b>' +
            gapped.map(g => g.name + '（' + esc((g.notes[0] || '该期无字形实例').slice(0, 46)) + '…）').join('；') + '</div>'
          : '') +
        (conflicts.length
          ? '<div class="hero-note warn"><b>本字存在 ' + conflicts.length + ' 条各家口径矛盾</b></div>'
          : '') +
      '</div>' +
    '</div>';
}

function renderChips(){
  const host = $('#chips');
  host.innerHTML = DATA.chars.map(c => {
    return '<button class="chip' + (c.char === state.char ? ' on' : '') + '" data-char="' + esc(c.char) + '">' +
      '<span class="g">' + esc(c.char) + '</span>' +
      '<span class="c">' + (c.total || 0) + ' 形</span>' +
    '</button>';
  }).join('');
  // 第二批 40 字接入后共 53 字，默认收成一条可横向滚动的字表，可展开成多行
  const tg = $('#chipsToggle');
  if (!tg) return;
  tg.hidden = DATA.chars.length <= 16;
  tg.textContent = state.chipsExpanded ? '收起字表' : ('展开全部 ' + DATA.chars.length + ' 字');
  host.classList.toggle('expanded', !!state.chipsExpanded);
  const on = host.querySelector('.chip.on');
  if (on && !state.chipsExpanded) host.scrollLeft = Math.max(0, on.offsetLeft - host.clientWidth / 2 + on.offsetWidth / 2);
}

function renderToolbar(model){
  const host = $('#toolbar');
  const maxByGroup = {};
  model.groups.forEach(g => { maxByGroup[g.id] = g.imgCount; });

  host.innerHTML =
    '<span class="tl">只看某期</span>' +
    '<div class="pillbar">' +
      model.groups.map(g =>
        '<button class="pill ' + (state.visible.has(g.id) ? 'on' : 'off') + '" data-cert="' + g.certLabel + '" data-group="' + g.id + '">' +
          '<span class="dot"></span>' + esc(g.name) +
          '<span style="font-variant-numeric:tabular-nums;opacity:.72">' + (g.gap ? '缺环' : g.imgCount) + '</span>' +
        '</button>').join('') +
      '<button class="pill" id="pillAll">全选</button>' +
    '</div>' +
    '<span class="sp"></span>' +
    '<div class="legend">' +
      '<i><span class="sq" style="background:var(--ok)"></span>确证</i>' +
      '<i><span class="sq" style="background:var(--doubt)"></span>存疑</i>' +
      '<i><span class="sq" style="background:var(--blank)"></span>出处空白</i>' +
      '<i><span class="sq" style="border:1px dashed var(--gapc)"></span>缺环</i>' +
      '<i><span class="sq" style="border:1px dashed #d8c49c;background:#fdf9f0"></span>汉典·授权存疑</i>' +
    '</div>';
}

function cardHTML(model, group, item, provText, certLabel, provType, confN){
  const isZ = item.kind === 'zdic';
  const title = model.char + ' · ' + group.name + ' · ' + stageInfo(item.stage_key).stage;
  const src = isZ ? '汉典 zdic' : (item.license || 'Public domain');
  const dup = DUP_BY_FILE[item.local_file];

  return '<button class="card' + (isZ ? ' zdic' : '') + '" ' +
      'data-act="card" data-group="' + group.id + '" data-file="' + esc(item.local_file) + '" ' +
      'data-sub="' + esc(item.stage_key) + '" title="' + esc(title) + '">' +
      '<span class="cert cert-' + certLabel + '">本期' + certLabel + '</span>' +
      '<div class="thumb"><img loading="lazy" src="' + esc(item.local_file) + '" alt="' + esc(title) + '"></div>' +
      '<div class="bd">' +
        '<span class="src">' + esc(src) + (dup ? ' · 同图重复' : '') + '</span>' +
        '<div class="prov">' +
          '<span class="tag">' + (provType ? esc(provType) + ' · ' : '') + '本期著录·非此图专属</span>' +
          '<span class="pvt">' + esc(provText || '本期无著录') + '</span>' +
        '</div>' +
        (confN ? '<div class="cwarn">⚠ 本期有 ' + confN + ' 条口径矛盾</div>' : '') +
      '</div>' +
    '</button>';
}

/* 抽屉里的「逐字字形」：每张图就是这一个字，从那件实物上切下来的。
   图源 CUHK《漢語多功能字庫》（© 版權所有，仅作学习引用）。 */
function glyphBlockHTML(recs, ch){
  if (!recs || !recs.length) return '';
  const card = r => {
    const ref = (r.stage === 'bronze' && r.ref) ? '集成 ' + r.ref
              : (r.ref ? 'CHANT ' + r.ref : '');
    return '<figure class="cg">' +
      '<img loading="lazy" src="' + esc(r.local_file) + '" alt="' + esc(ch) + ' · ' + esc(r.artifact || '') + '">' +
      '<figcaption>' +
        '<b>' + esc(r.artifact || r.stage_cn) + '</b>' +
        (r.era ? '［' + esc(r.era) + '］' : '') +
        (ref ? '<br>' + esc(ref) : '') +
      '</figcaption>' +
    '</figure>';
  };
  return '<div class="dsec"><h3>逐 字 字 形（' + recs.length + '）</h3>' +
    '<p class="tagline" style="margin-bottom:10px">下面每一张图都<b>只有「' + esc(ch) + '」这一个字</b>，' +
      '是从那件青铜器的拓片、那支简牍的实拍照、那方古玺的印面上切下来的；图下就是它的出处' +
      '（器名＋时代＋《殷周金文集成》号／简牍篇名＋简号／陶文与玺印汇编编号）。' +
      '<br><span class="tagline">图源：香港中文大學《漢語多功能字庫》（© 版權所有，无再分发许可），' +
      '此处仅作学习引用并逐张注明出处，不随本站对外转载。甲骨部分为字库的手摹字形，不是实物拓片。</span></p>' +
    '<div class="cg-grid">' + recs.map(card).join('') + '</div></div>';
}

/* 主轴：把七期串成一条线。节点集合与栏位集合完全一致（都由 state.visible 决定），
   所以节点永远对齐它下面那一栏；缺环期的节点是虚线圈，但线照样穿过它，不断线。 */
function renderAxis(model){
  const host = $('#axis');
  const visible = model.groups.filter(g => state.visible.has(g.id));
  const inner = $('#tlInner');
  if (inner) inner.style.setProperty('--tl-n', String(Math.max(1, visible.length)));
  if (!visible.length){ host.innerHTML = ''; return; }

  host.innerHTML = visible.map(g => {
    const gap = !!g.gap;
    const title = g.name + '（' + g.era + '　' + (g.yr || '') + '）\n' +
      (gap ? '本期无任何字形实例 —— 缺环' : '本期 ' + g.imgCount + ' 张字形 · 状态 ' + g.certLabel) +
      '\n点击只看／隐藏本期';
    return '<button class="node' + (gap ? ' gap' : '') + '" type="button" role="listitem"' +
        ' data-group="' + g.id + '" title="' + esc(title) + '"' + eraStyle(g.id) + '>' +
      '<span class="dot">' + (gap ? '缺' : g.imgCount) + '</span>' +
      '<span class="nm">' + esc(g.name) + '</span>' +
      '<span class="yr">' + esc(g.yr || '') + '</span>' +
      '<span class="ct">' + (gap ? '缺环' : g.imgCount + ' 张 · ' + esc(g.certLabel)) + '</span>' +
    '</button>';
  }).join('');
}

function renderTimeline(model){
  const host = $('#timeline');
  const visible = model.groups.filter(g => state.visible.has(g.id));
  const maxImg = Math.max(1, ...visible.map(g => g.imgCount));

  host.className = 'timeline';

  if (!visible.length){ host.innerHTML = '<p style="color:var(--muted)">七期都被筛掉了，点工具条上的期名恢复。</p>'; return; }

  /* 矛盾按「期」分组；不落在任何一期上的（主题不提期名）另外收一个块，别让它消失 */
  const usedTopics = [];
  host.innerHTML = visible.map(g => {
    const cert = g.certLabel;
    const pct = g.gap ? 0 : Math.round(g.imgCount / maxImg * 100);
    const pv = pickProv(g.evidence);
    const provText = pv ? (pv.citation || '') : '';
    const provType = pv ? (pv.type || '') : '';
    const conflicts = conflictsFor(model.char, model.variants)
      .filter(k => {
        const hay = (k.topic || '') + ' ' + (k.detail || '');
        return k.topic && (hay.includes(g.name) || g.keys.some(x => hay.includes(stageInfo(x).stage)));
      });
    conflicts.forEach(k => { if (usedTopics.indexOf(k.topic) < 0) usedTopics.push(k.topic); });

    let body = '';
    if (g.gap){
      body += '<div class="gap">' +
        '<div class="g1">缺 环</div>' +
        '<div class="g2">' + esc(g.name) + ' · 无字形实例</div>' +
        '<div class="g3">' + esc(g.notes[0] || '该期无字形，且来源未给出原因。') + '</div>' +
      '</div>';
    } else {
      body += g.subs.map(sub => {
        const key = model.char + '|' + g.id + '|' + sub.key;
        const cap = 8;
        const expanded = state.expanded.has(key);
        const list = expanded ? sub.items : sub.items.slice(0, cap);
        const more = sub.items.length - list.length;
        return '<div class="subgroup">' +
          '<div class="sh">' + esc(sub.label) + (sub.era ? ' · ' + esc(sub.era) : '') +
            '<span style="opacity:.7">' + sub.items.length + '</span></div>' +
          '<div class="cards">' +
            list.map(it => cardHTML(model, g, it, provText, cert, provType, conflicts.length)).join('') +
          '</div>' +
          (more > 0 || (expanded && sub.items.length > cap)
            ? '<button class="pill" data-act="more" data-key="' + esc(key) + '">' +
                (expanded ? '收起' : '展开全部 ' + sub.items.length + ' 张') + '</button>'
            : '') +
        '</div>';
      }).join('');
    }

    const evbox = g.evidence.length
      ? '<details class="evbox"><summary class="eh">' +
          '<span>本期著录 ' + g.evidence.length + ' 条</span>' +
          '<span>状态：' + cert + ' · 点开 ▾</span>' +
        '</summary>' +
          '<div class="ev-body">' +
          g.evidence.map(e =>
            '<div class="ei"><b>［' + esc(e.type || '著录') + '·' + esc(e.certainty || '') + '］</b> ' + esc(e.citation || '') +
            '<div class="ee">出处网站：' + esc(siteNames(e.source)) + '</div></div>').join('') +
          '</div>' +
        '</details>'
      : '';

    return '<article class="col" data-cert="' + cert + '"' + eraStyle(g.id) + '>' +
      '<div class="col-head">' +
        '<div class="h1"><span class="nm">' + esc(g.name) + '</span>' +
          '<span class="cnt">' + (g.gap ? '0 形' : g.imgCount + ' 形') + '</span></div>' +
        '<div class="era">' + esc(g.era) + '</div>' +
        '<div class="bar"><span style="width:' + pct + '%"></span></div>' +
      '</div>' +
      '<div class="col-body">' + body + evbox +
        (conflicts.length ? '<details class="conf-fold"><summary>⚠ 本期 ' + conflicts.length +
          ' 条口径矛盾（点开看全文）</summary>' +
          '<div class="cf-body">' +
            conflicts.map(k => '<div class="cd"><b>' + esc(k.topic) + '</b>' +
              '<div>' + esc(k.detail || '（无原文）') + '</div>' +
              (k.sources ? '<div class="cs">出处网站：' + k.sources.map(s => esc(siteNames(s))).join('、') + '</div>' : '') +
              '</div>').join('') +
          '</div></details>' : '') +
      '</div>' +
    '</article>';
  }).join('') + (function(){
    const left = conflictsFor(model.char, model.variants).filter(k => usedTopics.indexOf(k.topic) < 0);
    if (!left.length) return '';
    return '<div class="conf-left"><details class="conf-fold"><summary>⚠ 本字另有 ' + left.length +
        ' 条口径矛盾（不属于任何单一一期，点开看全文）</summary><div class="cf-body">' +
      left.map(k => '<div class="cd"><b>' + esc(k.topic) + '</b>' +
        '<div>' + esc(k.detail || '（无原文）') + '</div>' +
        (k.sources ? '<div class="cs">出处网站：' + k.sources.map(s => esc(siteNames(s))).join('、') + '</div>' : '') +
        '</div>').join('') +
      '</div></details></div>';
  })();
}

async function renderCompare(){
  const host = $('#compareWrap');
  if (!state.compare){ host.hidden = true; host.innerHTML = ''; return; }
  host.hidden = false;

  if (!state.compareChars.length){
    host.innerHTML = '<div class="toolbar"><span class="tl">选 2–4 个字做同期对比</span><div class="pillbar">' +
      DATA.chars.map(c => '<button class="pill" data-cmp="' + esc(c.char) + '">' + esc(c.char) + '</button>').join('') +
      '</div></div>';
    return;
  }

  await Promise.all(state.compareChars.map(ch => ensureChar(ch).catch(() => null)));
  const models = state.compareChars.map(ch => charObj(ch)).filter(Boolean).map(buildModel);
  const head = '<thead><tr><th>时代</th>' +
    models.map(m => '<th><div class="cg">' + esc(m.char) + '</div><div class="cl">' +
      m.totalImgs + ' 形 · 缺环 ' + m.gapCount + '</div></th>').join('') + '</tr></thead>';

  const rows = GROUPS.map(g => {
    const cells = models.map(m => {
      const grp = m.groups.find(x => x.id === g.id);
      if (!grp || grp.gap) return '<td><span class="cmp-gap">缺环</span></td>';
      const items = grp.subs.flatMap(s => s.items);
      const show = items.slice(0, 3);
      return '<td><div class="cmp-cell" data-act="cmpcell" data-char="' + esc(m.char) + '" data-group="' + g.id + '">' +
        show.map(it => '<span class="mini' + (it.kind === 'zdic' ? ' zdic' : '') + '">' +
          '<img loading="lazy" src="' + esc(it.local_file) + '" alt=""></span>').join('') +
        (items.length > show.length ? '<span class="more">+' + (items.length - show.length) + '</span>' : '') +
        (grp.cert ? '<span class="more">' + esc(grp.certLabel) + '</span>' : '') +
      '</div></td>';
    }).join('');
    return '<tr><th>' + esc(g.name) + '<span class="era">' + esc(g.era) + '</span></th>' + cells + '</tr>';
  }).join('');

  host.innerHTML =
    '<div class="toolbar"><span class="tl">对比中（最多 4 个字，点掉可换）</span><div class="pillbar">' +
      DATA.chars.map(c => '<button class="pill ' + (state.compareChars.includes(c.char) ? 'on' : '') + '" data-cmp="' + esc(c.char) + '">' +
        esc(c.char) + '</button>').join('') +
    '</div></div>' +
    '<table class="cmp-table">' + head + '<tbody>' + rows + '</tbody></table>';
}

function renderFooter(){
  const gs = DATA.glyph_source || {}, zs = DATA.zdic_source || {}, cl = DATA.certainty_levels || {};
  const files = (DATA.generated_from || []).map(f => '<li><code>' + esc(f) + '</code></li>').join('');
  /* 原始文件名与路径统一收进折叠区：正文只出现「出处网站名」 */
  const techBlock =
    '<details class="ftech"><summary>技 术 核 验 信 息</summary>' +
      '<p>下列是本站内部的文件名与路径，仅供复核与二次分发时定位，日常浏览无需理会。</p>' +
      '<ul>' + files + '</ul>' +
      '<p>配套全文核对表：<code>' + esc(DATA.companion_markdown || '') + '</code></p>' +
      '<p>数据入口：字表 <code>' + esc(INDEX_URL) + '</code> ＋ 单字分片 <code>docs/data/chain/&lt;字&gt;.json</code>' +
        '（首屏只读字表，选中某字时才读该字分片；本站不复制、不修改这些文件）。</p>' +
      '<p>图源清单：<code>' + esc(gs.manifest || '') + '</code>　逐字字形图清单：<code>' + esc(CG_URL) + '</code>' +
        '　补充图源清单：<code>' + esc(zs.manifest || '') + '</code>（本地目录 <code>' + esc(zs.local_dir || '') + '</code>）</p>' +
    '</details>';
  const certRows = Object.keys(cl).map(k => '<li><b>' + esc(k) + '</b>：' + esc(cl[k]) + '</li>').join('');
  const unv = DATA.unverified_summary_sources || {};
  const unvList = Object.keys(unv).map(k => '<li>' + esc(siteNames(k)) + '：' + unv[k].length + ' 项待核实</li>').join('');

  const counts = gs.counts || {};
  const totalImgs = DATA.chars.reduce((n,c) => n + (c.total || 0), 0);
  const ls = counts.license_summary || {};
  const licText = Object.keys(ls).length
    ? Object.keys(ls).map(k => esc(k) + ' ' + ls[k] + ' 条').join('、')
    : '按原声明标注';

  $('#footer').innerHTML =
  '<div class="footer-card">' +
    '<div class="footer-grid">' +
      '<div>' +
        '<h4>数 据 来 源</h4>' +
        '<p>本站不生产著录，只把下列公开来源整理成「字 × 期」的证据链；每条著录都可回溯到原站。</p>' +
        '<ul class="srclist">' +
          '<li><b>漢語多功能字庫</b>（香港中文大學 · <a href="https://humanum.arts.cuhk.edu.hk/Lexis/lexi-mf/" target="_blank" rel="noopener">humanum.arts.cuhk.edu.hk</a>）——甲骨片号、金文器名与《殷周金文集成》号、简牍篇名＋简号、《说文》卷次与构形理据</li>' +
          '<li><b>汉语国学</b>（<a href="https://www.hanyuguoxue.com/zidian/" target="_blank" rel="noopener">hanyuguoxue.com</a>）——甲骨组类、金文时代、简帛／石经／传抄古文的载体清单</li>' +
          '<li><b>维基文库</b>（<a href="https://zh.wikisource.org/" target="_blank" rel="noopener">zh.wikisource.org</a>）——汉碑与唐碑录文，用于逐字核实</li>' +
          '<li><b>Wikimedia Commons</b>（<a href="https://commons.wikimedia.org/" target="_blank" rel="noopener">commons.wikimedia.org</a>）——字形摹写图（ACC 系列）与实物照片／拓片</li>' +
          '<li><b>漢典 zdic.net</b>（<a href="https://zdic.net/" target="_blank" rel="noopener">zdic.net</a>）——补充字形图（授权存疑，单独标注）</li>' +
        '</ul>' +
        techBlock +
      '</div>' +
      '<div>' +
        '<h4>图 源 一 · 公 有 领 域</h4>' +
        '<p><b>' + esc(gs.name || '') + '</b></p>' +
        '<p>授权：<code>Public domain</code>，<code>AttributionRequired = false</code>。</p>' +
        '<p class="danger">' + esc(gs.warning || '') + '</p>' +
        '<p>底层字编：' + esc(gs.trace_source || '') + '</p>' +
      '</div>' +
      '<div>' +
        '<h4>图 源 二 · 授 权 存 疑</h4>' +
        '<p><b>' + esc(zs.name || '') + '</b></p>' +
        '<p>授权状态：<code>' + esc(zs.license_status || '') + '</code>。</p>' +
        '<p class="danger">' + esc(zs.license_note || '') + '</p>' +
      '</div>' +
      '<div>' +
        '<h4>核 对 状 态 三 档</h4>' +
        '<ul>' + certRows + '</ul>' +
        '<p style="margin-top:9px">本站把「<b>缺环</b>」（该期没有任何字形图）与「<b>出处空白／存疑</b>」（有图但著录不可核实或口径不一）分开显示。</p>' +
      '</div>' +
      '<div>' +
        '<h4>未 能 核 实 清 单</h4>' +
        '<ul>' + (unvList || '<li>无</li>') + '</ul>' +
        (DATA.legacy_svg_files && DATA.legacy_svg_files.length
          ? '<p style="margin-top:9px">另有 ' + DATA.legacy_svg_files.length + ' 个遗留矢量原件未纳入主清单，仅在「技术核验信息」里列出。</p>'
          : '') +
        ((DATA.duplicate_files || []).length
          ? '<p style="margin-top:9px">另有 ' + DATA.duplicate_files.length + ' 组简繁字头共用同一张图，实际授权为 <b>' +
            esc((DATA.duplicate_files[0] || {}).effective_license || '') + '</b>。</p>'
          : '') +
      '</div>' +
    '</div>' +
    '<div class="footer-legal">' +
      '<h4>免 责 声 明</h4>' +
      '<ol>' +
        '<li><b>用途</b>：本站为个人学习、教学与研究用途的非商业项目，不提供任何商业授权；站内内容不构成鉴定意见或学术定论。</li>' +
        '<li><b>字形图的性质</b>：站内 ' + totalImgs + ' 张字形图全部是依据《說文解字》（徐鉉本）、《六書通》、《金文編》、《續甲骨文編》等字编<b>重绘的摹写</b>，不是文物照片、拓片或摹本原件，笔画细节可能与文物原貌有出入。' + esc(gs.warning || '') + '</li>' +
        '<li><b>授权状况</b>：Wikimedia Commons 部分 ' + (counts.records || '') + ' 条 —— ' + licText + '，均按原声明标注；汉典 zdic 部分 ' + (zs.record_count || '') + ' 张<b>授权存疑</b>：该站条款页 §四自述奉行 CC0，但其字源字形图重摹自《甲骨文编》《金文编》《战国古文字典》等仍有版权的现代字编，CC0 难以覆盖该衍生图，故本站仅作学习参考，权利状态以原站为准。</li>' +
        '<li><b>逐字字形图</b>：每个字那一行下面的小图，是从实物上切下来的<b>单字</b>（青铜器拓片、简牍实拍、古玺印面），图上只有这一个字，图下标注器名＋时代＋集成号／简牍篇名＋简号／汇编编号。图片取自香港中文大學《漢語多功能字庫》，该站页脚为「© 版權所有」、未给出再分发许可，本站仅按学习与研究目的引用并逐张注明出处，<b>不对外转载</b>；甲骨部分为该库的手摹字形，不是实物拓片。整器／整碑照片一律不放——那种图上有成百上千字，读者找不到目标字。</li>' +
        '<li><b>准确性</b>：实物著录（甲骨片号、青铜器名及《殷周金文集成》号、简号、碑名、《说文》卷次）取自公开学术来源，可能存在转述错误或各家口径不一；一切以原始报告与底本为准，本站不对引用准确性作担保。</li>' +
        '<li><b>侵权处理</b>：若权利人认为本站内容侵犯其合法权益，请联系站点维护者，经核实后将立即删除或替换相关内容。</li>' +
        '<li><b>背景图</b>：页面顶部的书法横带、整页极淡的水印层、页脚卷尾，都取自 Wikimedia Commons 的<b>公有领域</b>扫描件（Public domain / CC0），每次刷新随机换；作者、许可与原页逐件记录在 <code>assets/bg/manifest.json</code>。它们只是氛围，不承载任何字形证据；水印层透明到 6% 上下，只出现在卡片缝隙与页边，正文区域没有任何覆盖。</li>' +
      '</ol>' +
      '<p class="lg-foot">数据整理：' + esc(DATA.generated_by || '') + '　|　字形图与实物图均标注到原站　|　技术文件路径见上方「技术核验信息」</p>' +
    '</div>' +
    '<div class="footer-bottom">' +
      '<span>汉字字形演变 · 证据链时间轴　|　七期：' + GROUPS.map(g => g.name).join(' / ') + '　|　' +
        DATA.chars.length + ' 字 · 共 ' + DATA.chars.reduce((n,c) => n + (c.total || 0), 0) + ' 张字形</span>' +
      '<span>摹写 ≠ 实物　|　数据整理：' + esc(DATA.generated_by || '') + '</span>' +
    '</div>' +
  '</div>' +
  '<div class="footer-tail" aria-hidden="true"></div>';
}

/* --------------------------------------------------------------- 抽屉 */
function findItem(c, localFile){
  for (const s of c.stages){
    for (const im of (s.glyph_images || [])) if (im.local_file === localFile) return { item:im, kind:'commons', stage:s };
  }
  for (const z of (c.zdic_glyphs || [])) if (z.local_file === localFile) return { item:z, kind:'zdic', stage:null };
  return null;
}

function openDrawer(charName, groupId, localFile, subKey){
  const c = charObj(charName);
  if (!c) return;
  const model = buildModel(c);
  const group = model.groups.find(g => g.id === groupId);
  const found = localFile ? findItem(c, localFile) : null;
  const item = found ? found.item : null;
  const kind = found ? found.kind : null;
  const conflicts = conflictsFor(model.char, model.variants);

  const p = [];
  const techRows = [];                       // 收进抽屉底部「技术核验信息」，默认不显示
  const groupGlyphs = glyphsFor(group.id, model.char);
  let licText = '—';
  p.push('<div class="drawer-head"><div>' +
    '<h2>' + esc(model.char) + '　·　' + esc(group.name) + (item ? '　·　' + esc(stageInfo(item.stage_key).stage) : '') + '</h2>' +
    '<div class="sub">' + esc(group.era) + '　|　本期核对状态：<b>' + esc(group.certLabel) + '</b>　|　字形 ' + group.imgCount + ' 张</div>' +
    '</div><button class="x-btn" data-act="close" title="关闭">✕</button></div><div class="drawer-body">');

  if (item){
    p.push('<div class="dsec"><div class="dbign"><img src="' + esc(item.local_file) + '" alt="' + esc(model.char) + ' 字形"></div></div>');
    licText = (item.license || '—') + (DUP_BY_FILE[item.local_file] ? '　⚠ 该文件与另一条记录实为同图，实际授权为 ' + (DUP_BY_FILE[item.local_file].effective_license || '') : '');
    techRows.push(['声明授权', licText]);
    if (kind === 'commons'){
      techRows.push(['Commons 文件名', item.commons_title || '—']);
      if (item.direct_url) techRows.push(['原图直链', item.direct_url]);
    } else {
      if (item.image_url) techRows.push(['汉典原图', item.image_url]);
      if (item.source_page) techRows.push(['来源页面', item.source_page]);
      techRows.push(['汉典图片分类', (item.zdic_cat || '') + (ZDIC_CAT_LABEL[item.zdic_cat] ? '（' + ZDIC_CAT_LABEL[item.zdic_cat] + '）' : '')]);
    }
    techRows.push(['本地路径', item.local_file]);
    if (item.license_note) techRows.push(['授权说明', item.license_note]);
    techRows.push(['是否带著录号', item.has_catalogue_number ? '是' : '否']);
  }

  p.push('<div class="dsec"><h3>本 期 着 录（' + group.evidence.length + ' 条）</h3>');
  if (group.evidence.length){
    group.evidence.forEach(e => {
      p.push('<div class="eitem"><div class="et">' +
        '<span class="ty">' + esc(e.type || '著录') + '</span>' +
        '<span class="ty" style="background:#fff;border-color:#dfd9d1;color:var(--muted)">' + esc(e.certainty || '') + '</span>' +
        '<span class="tagline">' + (e.specific_to_glyph ? '此图专属' : '本期代表著录 · 非此图专属') + '</span>' +
        '</div><div class="cite">' + esc(e.citation || '') + '</div>' +
        '<div class="sr">出处网站：' + esc(siteNames(e.source)) + '</div></div>');
    });
  } else {
    p.push('<div class="note">该期没有任何著录条目。</div>');
  }
  p.push('</div>');

  p.push(glyphBlockHTML(groupGlyphs, model.char));

  if (item){
    p.push('<div class="dsec"><h3>图 源 与 授 权</h3><div class="dkv">' +
      [['图源', kind === 'zdic' ? '汉典 zdic.net「字源字形」（授权存疑）' : 'Wikimedia Commons ACC 系列（公有领域）'],
       ['声明授权', licText],
       ['是否摹写', item.is_tracing_not_artifact ? '是 —— 依字编重绘，不是文物照片或拓片' : '—']
      ].map(r => '<div class="row"><div class="k">' + esc(r[0]) + '</div><div class="v">' + esc(r[1]) + '</div></div>').join('') +
      '</div><p class="tagline" style="margin-top:8px">文件名、直链、图片分类、本地路径与著录来源文档，都收在下面的「技术核验信息」里。</p></div>');
  }

  if (group.notes.length){
    p.push('<div class="dsec"><h3>本 期 说 明</h3>' +
      group.notes.map(n => '<div class="note" style="margin-bottom:9px">' + esc(n) + '</div>').join('') + '</div>');
  }

  if (conflicts.length){
    p.push('<div class="dsec"><h3>口 径 矛 盾</h3>' +
      conflicts.map(k => '<div class="conf"><div class="ct">' + esc(k.topic) + '</div>' +
        '<div class="cd">' + esc(k.detail || '') + '</div>' +
        (k.sources ? '<div class="cs">来源：' + k.sources.map(s => esc(siteNames(s))).join('、') + '</div>' : '<div class="cs">来源：汉典 zdic 补充图源核对</div>') +
        '</div>').join('') + '</div>');
  }

  const srcs = Array.from(new Set(group.evidence.map(e => e.source).filter(Boolean)));
  srcs.forEach(s => techRows.push(['著录来源文档', s]));
  if (techRows.length){
    p.push('<details class="dsec tech"><summary>技 术 核 验 信 息</summary><div class="dkv">' +
      techRows.map(r => '<div class="row"><div class="k">' + esc(r[0]) + '</div><div class="v' +
        (r[0] === '本地路径' ? ' mono' : '') + '">' + esc(r[1]) + '</div></div>').join('') +
      '</div>' +
      ((DATA.generated_from || []).length
        ? '<p class="tagline" style="margin-top:8px">数据由以下文档汇总：<code>' +
          (DATA.generated_from || []).map(esc).join('</code>、<code>') + '</code></p>'
        : '') +
      '</details>');
  }

  p.push('<div class="dsec btn-row">' +
    (item ? '<a class="line-btn" href="' + esc(item.local_file) + '" target="_blank" rel="noopener">在新窗口打开原图</a>' : '') +
    '<button class="line-btn" data-act="close">关闭</button></div>');

  p.push('</div>');
  $('#drawer').innerHTML = p.join('');
  $('#drawer').hidden = false;
  $('#drawerMask').hidden = false;
  $('#drawer').scrollTop = 0;
}
function closeDrawer(){ $('#drawer').hidden = true; $('#drawerMask').hidden = true; $('#drawer').innerHTML = ''; }

/* ---------------------------------------------------- 导出 / 打印 */
const IMG_CACHE = new Map();
function loadImg(src){
  if (IMG_CACHE.has(src)) return IMG_CACHE.get(src);
  const pr = new Promise(res => {
    const im = new Image();
    im.onload = () => res(im);
    im.onerror = () => res(null);
    im.src = src;
  });
  IMG_CACHE.set(src, pr);
  return pr;
}
function roundRect(g, x, y, w, h, r){
  g.beginPath();
  g.moveTo(x + r, y);
  g.arcTo(x + w, y, x + w, y + h, r);
  g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r);
  g.arcTo(x, y, x + w, y, r);
  g.closePath();
}
function drawContain(g, img, x, y, w, h){
  if (!img || !img.naturalWidth) return;
  const r = Math.min(w / img.naturalWidth, h / img.naturalHeight);
  const dw = img.naturalWidth * r, dh = img.naturalHeight * r;
  g.drawImage(img, x + (w - dw) / 2, y + (h - dh) / 2, dw, dh);
}

async function exportPng(){
  const c = charObj(state.char);
  if (!c) return;
  const model = buildModel(c);
  const groups = model.groups.filter(g => state.visible.has(g.id) && g.imgCount > 0);
  if (!groups.length){ toast('当前筛选下没有可导出的字形'); return; }

  const PAD = 46, LABEL = 250, CELL = 240, GAPX = 18, COLS = 4;
  const W = PAD * 2 + LABEL + COLS * CELL + (COLS - 1) * GAPX;
  const HEAD = 190, ROWH = CELL + 44, FOOT = 150;
  const H = HEAD + groups.length * ROWH + FOOT;
  const S = 2;

  const cv = document.createElement('canvas');
  cv.width = W * S; cv.height = H * S;
  const g = cv.getContext('2d');
  g.scale(S, S);

  const SANS = '-apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif';
  const SERIF = '"Songti SC","STSong","SimSun",serif';
  const KAI = '"Kaiti SC","KaiTi","STKaiti",serif';

  g.fillStyle = '#f7f5f2'; g.fillRect(0, 0, W, H);
  g.fillStyle = '#1f1d1a'; g.font = '600 34px ' + SERIF;
  g.fillText('汉字字形演变 · 证据链时间轴', PAD, 72);
  g.font = '400 15px ' + SANS; g.fillStyle = '#8c8680';
  g.fillText('七期共 ' + model.totalImgs + ' 张摹写字形　·　公有领域 ' + model.commonCnt + ' + 汉典补充 ' + model.zdicCnt +
             '　·　缺环 ' + model.gapCount + ' 期', PAD, 100);
  g.fillStyle = '#1f1d1a'; g.font = '400 62px ' + KAI;
  g.fillText(model.char, PAD, 168);
  g.font = '400 14px ' + SANS; g.fillStyle = '#8c8680';
  g.fillText('字形图均为依字编重绘的摹写，不是文物照片或拓片　|　实物著录挂在期一级，非单图专属', PAD + 92, 168);

  let y = HEAD;
  for (const grp of groups){
    roundRect(g, PAD, y, W - PAD * 2, ROWH - 16, 12);
    g.fillStyle = '#ffffff'; g.fill();
    g.strokeStyle = '#e6e1d9'; g.lineWidth = 1; g.stroke();

    g.fillStyle = '#1f1d1a'; g.font = '600 20px ' + SERIF;
    g.fillText(grp.name, PAD + 20, y + 40);
    g.fillStyle = '#8c8680'; g.font = '400 12px ' + SANS;
    g.fillText(grp.era, PAD + 20, y + 62);
    g.fillText(grp.imgCount + ' 形　·　本期 ' + grp.certLabel, PAD + 20, y + 84);
    const ev0 = grp.evidence[0];
    if (ev0) g.fillText('代表著录：' + String(ev0.citation || '').slice(0, 26) + '…', PAD + 20, y + 108);

    const items = grp.subs.flatMap(s => s.items).slice(0, COLS);
    for (let i = 0; i < items.length; i++){
      const x = PAD + LABEL + i * (CELL + GAPX), ty = y + 16, box = CELL - 34;
      roundRect(g, x, ty, box, box, 8);
      g.fillStyle = '#fbfaf8'; g.fill();
      g.strokeStyle = items[i].kind === 'zdic' ? '#d8c49c' : '#eee9e2';
      if (items[i].kind === 'zdic'){ g.setLineDash([4, 3]); }
      g.stroke(); g.setLineDash([]);
      const im = await loadImg(items[i].local_file);
      drawContain(g, im, x + 10, ty + 10, box - 20, box - 20);
      g.fillStyle = items[i].kind === 'zdic' ? '#8a6c37' : '#8c8680';
      g.font = '400 11px ' + SANS;
      g.fillText(items[i].kind === 'zdic' ? '汉典·授权存疑' : '公有领域', x + 4, ty + box + 4);
    }
    if (grp.imgCount > items.length){
      g.fillStyle = '#8c8680'; g.font = '400 12px ' + SANS;
      g.fillText('+ ' + (grp.imgCount - items.length) + ' 形（站内展开）',
        PAD + LABEL + items.length * (CELL + GAPX), y + ROWH / 2);
    }
    y += ROWH;
  }

  g.fillStyle = '#8c8680'; g.font = '400 12px ' + SANS;
  g.fillText('图源一 Wikimedia Commons ACC（Public domain，摹写；底层《說文解字》《六書通》《金文编》《續甲骨文编》）' +
             '　|　图源二 汉典 zdic.net（授权存疑，仅作研究备份）', PAD, H - 66);
  g.fillText('数据来源 docs/data/chain/index.json（字表）＋ docs/data/chain/<字>.json（单字，按需加载）　|　本站把「缺环」与「有图无著录」分开显示　|　生成时间 ' +
             new Date().toLocaleString('zh-CN'), PAD, H - 44);
  g.fillText('http://localhost:8000/　汉字字形演变 · 证据链时间轴', PAD, H - 22);

  cv.toBlob(b => {
    if (!b){ toast('导出失败，请改用「打印 → 另存为 PDF」'); return; }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(b);
    a.download = '汉字字形证据链_' + model.char + '.png';
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    toast('已导出 PNG（每期最多 4 形；完整清单请在站内查看）');
  }, 'image/png');
}

/* --------------------------------------------------------------- 事件 */
function hashChar(){
  try { return decodeURIComponent((location.hash || '').replace(/^#/, '')).trim(); }
  catch (e) { return ''; }
}
function syncHash(ch){
  const want = '#' + encodeURIComponent(ch);
  if (location.hash === want) return;
  try { history.replaceState(null, '', want); } catch (e) { location.hash = ch; }
}

function switchChar(ch, opts){
  const nc = normChar(ch);
  if (!CHAR_LOOKUP.has(nc)){
    toast('数据集里没有「' + nc + '」。可查：' + DATA.chars.map(c => c.char).join(' '));
    return Promise.resolve(false);
  }
  return ensureChar(nc).then(() => {
    state.char = nc;
    state.expanded.clear();
    renderChips(); renderAll();
    syncHash(nc);
    if (!(opts && opts.silent)) window.scrollTo({ top:0, behavior:'smooth' });
    return true;
  }).catch(err => {
    toast('读取「' + nc + '」的数据失败：' + err);
    return false;
  });
}

function renderAll(){
  const c = charObj(state.char);
  if (!c) return;
  const model = buildModel(c);
  renderHero(model);
  renderChips();
  renderToolbar(model);
  renderAxis(model);
  renderTimeline(model);
  renderCompare();
}

function wire(){
  window.addEventListener('hashchange', () => {
    const t = hashChar();
    if (t && t !== state.char && CHAR_LOOKUP.has(t)) switchChar(t, { silent:true });
  });
  const tgl = $('#chipsToggle');
  if (tgl) tgl.addEventListener('click', () => {
    state.chipsExpanded = !state.chipsExpanded;
    renderChips();
  });
  const sInput = $('#searchInput');
  if (sInput){
    sInput.addEventListener('input', () => {
      clearTimeout(sInput._t);
      sInput._t = setTimeout(updateSearchUI, 110);
    });
    sInput.addEventListener('focus', () => {
      loadPinyin();
      if (String(sInput.value || '').trim()) updateSearchUI();
      else showHint('可直接输入汉字；也可以输入拼音（如 <b>mu</b>、<b>xue</b>），再从弹出的同音字里选。');
    });
    sInput.addEventListener('keydown', e => {
      const box = $('#sug');
      const open = box && !box.hidden;
      if (e.key === 'Escape'){ hideSug(); hideHint(); return; }
      if (!open) return;
      const items = Array.from(box.querySelectorAll('.sug-i'));
      if (!items.length) return;
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp'){
        e.preventDefault();
        SUG.active = (SUG.active + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length;
        items.forEach((el, i) => el.classList.toggle('on', i === SUG.active));
        if (items[SUG.active]) items[SUG.active].scrollIntoView({ block:'nearest' });
      } else if (e.key === 'Enter' && SUG.active >= 0){
        e.preventDefault();
        pickChar(items[SUG.active].dataset.mv || items[SUG.active].dataset.py);
      }
    });
  }
  $('#searchForm').addEventListener('submit', e => {
    e.preventDefault();
    const raw = $('#searchInput').value;
    if (!raw.trim()) return;
    /* 拼音提交：直接进第一个同音字 */
    if (/^[a-z\u00c0-\u024f\u0300-\u036f' ]+$/i.test(raw.trim())){
      const key = pyNorm(raw);
      loadPinyin().then(() => {
        const list = PY.syl[key] || [];
        if (!list.length){
          showHint('没有找到拼音 <b>' + esc(raw.trim()) + '</b> 对应的已收录字。');
          return;
        }
        pickChar(list[0][2]);
      });
      return;
    }
    const nc = normChar(raw);
    if (!CHAR_LOOKUP.has(nc)){
      updateSearchUI();                 /* 直接给「未收录」内联提示，不再弹黑框 */
      return;
    }
    $('#searchInput').value = '';
    switchChar(nc);
  });

  document.addEventListener('click', e => {
    const sugHit = e.target.closest('[data-py]');
    if (sugHit){ pickChar(sugHit.dataset.mv || sugHit.dataset.py); return; }
    const jumpHit = e.target.closest('[data-jump]');
    if (jumpHit){ pickChar(jumpHit.dataset.jump); return; }
    if (!e.target.closest('#searchWrap')){ hideSug(); hideHint(); }

    const more = e.target.closest('[data-act="more"]');
    if (more){
      const k = more.dataset.key;
      state.expanded.has(k) ? state.expanded.delete(k) : state.expanded.add(k);
      renderAll();
      return;
    }
    const close = e.target.closest('[data-act="close"]');
    if (close){ closeDrawer(); return; }

    const cmp = e.target.closest('[data-cmp]');
    if (cmp){
      const ch = cmp.dataset.cmp;
      const i = state.compareChars.indexOf(ch);
      if (i >= 0) state.compareChars.splice(i, 1);
      else if (state.compareChars.length >= 4){ toast('最多对比 4 个字'); }
      else state.compareChars.push(ch);
      renderCompare();
      return;
    }
    const cell = e.target.closest('[data-act="cmpcell"]');
    if (cell){ openDrawer(cell.dataset.char, cell.dataset.group, null, null); return; }

    const card = e.target.closest('[data-act="card"]');
    if (card){
      openDrawer(state.char, card.dataset.group, card.dataset.file, card.dataset.sub);
      return;
    }
    const chip = e.target.closest('[data-char]');
    if (chip){ switchChar(chip.dataset.char); return; }

    const pill = e.target.closest('[data-group]');
    if (pill){
      const id = pill.dataset.group;
      state.visible.has(id) ? state.visible.delete(id) : state.visible.add(id);
      renderAll();
      return;
    }
    if (e.target.closest('#pillAll')){
      state.visible = new Set(GROUPS.map(g => g.id));
      renderAll();
      return;
    }
  });

  $('#drawerMask').addEventListener('click', closeDrawer);
  document.addEventListener('keydown', e => { if (e.key === 'Escape') closeDrawer(); });

  $('#btnCompare').addEventListener('click', async () => {
    state.compare = !state.compare;
    $('#btnCompare').classList.toggle('on', state.compare);
    if (state.compare && !state.compareChars.length){
      state.compareChars = [state.char];
      const other = DATA.chars.map(c => c.char).find(x => x !== state.char);
      if (other) state.compareChars.push(other);
    }
    await renderCompare();
    if (state.compare) $('#compareWrap').scrollIntoView({ behavior:'smooth', block:'start' });
  });

  $('#btnPrint').addEventListener('click', () => {
    if (confirm('「确定」＝打印 / 另存为 PDF（版式最佳）\n「取消」＝导出 PNG 图片')) {
      window.print();
    } else {
      exportPng();
    }
  });
}

/* --------------------------------------------------------------- 启动 */
/* 首屏书法横带：从 assets/bg/manifest.json 里随机挑一张公有领域名作。
   只是氛围，不承载任何证据；取不到就整条不带，不让它影响正文。 */
const BG_URL = 'assets/bg/manifest.json';
async function loadInkline(){
  const band = $('#inkline');
  const img = $('#inklineImg');
  if (!band || !img) return;
  try{
    const res = await fetch(BG_URL, { cache:'force-cache' });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const json = await res.json();
    const items = (json.items || []).filter(it => it && it.file);
    if (!items.length) throw new Error('清单为空');
    // ?bg=<slug> 可指定某一件（方便挑选背景或截图），否则每次随机
    let forced = null;
    try{
      const m = /[?&]bg=([^&#]+)/.exec(location.search || '');
      if (m){
        const want = decodeURIComponent(m[1]);
        forced = items.filter(it => it.slug === want)[0] || null;
      }
    }catch(e){ /* 参数坏了就当没给 */ }
    const pick = forced || items[Math.floor(Math.random() * items.length)];
    await new Promise((ok, no) => {
      img.onload = ok;
      img.onerror = no;
      img.src = pick.file;
    });
    if (pick.opacity) img.style.opacity = String(pick.opacity);
    // 整页水印层（S3 平铺 + 向下渐淡；B2 顶部让出书法横带的高度）
    const root = document.documentElement;
    const vHost = document.getElementById('vBehind');
    if (vHost){
      /* 只挑长宽比 ≤ 3.2 的图：极端的横条（截图里最宽的是 48.8:1）平铺会变成细密条纹 */
      const wide = items.filter(it => it.width && it.height && (it.width / it.height) <= 3.2);
      const vPool = wide.length ? wide : items;
      const bg = vPool[Math.floor(Math.random() * vPool.length)];
      const bgOp = Math.max(0.035, Math.min(0.100, (bg.opacity || 0.44) * 0.182));
      vHost.style.setProperty('--vbg-o', bgOp.toFixed(3));
      vHost.innerHTML = '';
      for (let i = 0; i < 24; i++){
        const im = document.createElement('img');
        im.src = bg.file; im.alt = ''; im.decoding = 'async';
        /* 隔一张镜像一次：上下拼接处图案连续，不会出现明显的重复接缝 */
        if (i % 2) im.style.transform = 'scaleY(-1)';
        vHost.appendChild(im);
      }
      vHost.dataset.title = bg.commons_title || '';
    }
    // 页脚卷尾（方案 5）：优先拓片，保证与纸底有足够反差
    const rubs = items.filter(it => it.kind === 'rubbing');
    const pool = rubs.length ? rubs : items;
    const tail = pool[Math.floor(Math.random() * pool.length)];
    root.style.setProperty('--vtail', 'url("' + tail.file + '")');
    root.style.setProperty('--vtail-o', tail.kind === 'rubbing' ? '0.34' : '0.22');
    band.dataset.title = pick.commons_title || '';
    band.dataset.license = pick.license || '';
    band.dataset.url = pick.description_url || '';
    band.hidden = false;
  } catch (err){
    band.hidden = true;                     /* 拿不到就当没有背景，页面照常 */
  }
}

(async function init(){
  try{
    const res = await fetch(INDEX_URL, { cache:'no-cache' });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    DATA = await res.json();
  } catch (err){
    $('#loading').innerHTML = '<div style="max-width:520px;text-align:center;line-height:1.9">' +
      '<b style="color:#7d5a24">读取证据链索引失败</b><br>' +
      esc(String(err)) + '<br><br>' +
      '请用本地服务器打开本页（直接双击 index.html 会因浏览器同源策略读不到 JSON）：<br>' +
      '<code style="background:#fff;padding:2px 8px;border-radius:5px;border:1px solid #e6e1d9">双击 serve.bat</code> 或 ' +
      '<code style="background:#fff;padding:2px 8px;border-radius:5px;border:1px solid #e6e1d9">python -m http.server 8000</code><br>' +
      '然后访问 http://localhost:8000/</div>';
    return;
  }

  (DATA.stage_order || []).forEach(s => { STAGE_INFO[s.stage_key] = s; });
  (DATA.chars || []).forEach(c => { CHAR_LOOKUP.add(c.char); });
  (DATA.duplicate_files || []).forEach(d => { DUP_BY_FILE[d.local_file] = d; });
  if (DATA.glyph_source && DATA.glyph_source.zdic_cat_labels)
    Object.assign(ZDIC_CAT_LABEL, DATA.glyph_source.zdic_cat_labels);

  await loadCuhk();
  loadInkline();                            /* 不阻塞首屏：背景慢慢来 */

  const fromHash = hashChar();
  if (fromHash && CHAR_LOOKUP.has(fromHash)) state.char = fromHash;
  if (!CHAR_LOOKUP.has(state.char)) state.char = DATA.chars[0].char;

  const total = DATA.chars.reduce((n,c) => n + (c.total || 0), 0);
  renderFooter();
  try {
    await ensureChar(state.char);
    renderAll();
  } catch (err){
    toast('读取「' + state.char + '」失败：' + err);
  }
  wire();

  $('#loading').hidden = true;
  toast('已载入 ' + DATA.chars.length + ' 字 · 共 ' + total + ' 张字形（单字数据按需加载）');
})();
