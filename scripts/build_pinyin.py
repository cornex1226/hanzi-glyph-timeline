#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
生成 docs/data/pinyin.json —— 供站内搜索框做「拼音 → 同音字」提示。

设计取舍：
  * 只收录**本站实际有数据**的字（53 个简体键 + 它们的异体/繁体字头），
    这样提示列表里不会出现点了没反应的「已收录之外」的字。
  * 读音来源用 Unicode 官方的 Unihan（kMandarin），不引第三方库，运行期零依赖；
    本脚本只在构建期跑一次，产物 pinyin.json 入库。
  * 索引键用「去声调 + ü→v」的无声调拼音（mu / lv），同时补一个 v→u 的别名键，
    于是 lv / lü / lu 都能命中。

用法：
  python scripts/build_pinyin.py            # 生成
  python scripts/build_pinyin.py --check    # 只校验现有产物与数据是否同步
"""
import json
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAIN_INDEX = os.path.join(ROOT, 'docs', 'data', 'chain', 'index.json')
OUT = os.path.join(ROOT, 'docs', 'data', 'pinyin.json')
UNIHAN_URL = 'https://www.unicode.org/Public/UCD/latest/ucd/Unihan.zip'
CACHE_DIR = os.path.join(os.environ.get('TEMP', '/tmp'), 'dsh_unihan')
CACHE_ZIP = os.path.join(CACHE_DIR, 'Unihan.zip')

# 繁体 / 异体字头 → 数据集里的简体键（与 assets/app.js 的 ALIASES 保持一致）
ALIASES = {'學': '学', '斅': '学', '從': '从', '𨑢': '从', '華': '花',
           '雲': '云', '艸': '草', '靁': '雷', '𦷣': '草'}

TONE = {
    'ā': 'a', 'á': 'a', 'ǎ': 'a', 'à': 'a',
    'ē': 'e', 'é': 'e', 'ě': 'e', 'è': 'e',
    'ī': 'i', 'í': 'i', 'ǐ': 'i', 'ì': 'i',
    'ō': 'o', 'ó': 'o', 'ǒ': 'o', 'ò': 'o',
    'ū': 'u', 'ú': 'u', 'ǔ': 'u', 'ù': 'u',
    'ǖ': 'v', 'ǘ': 'v', 'ǚ': 'v', 'ǜ': 'v', 'ü': 'v',
    'ń': 'n', 'ň': 'n', 'ǹ': 'n', 'ḿ': 'm', 'm̀': 'm',
}


def toneless(py):
    out = []
    for ch in py:
        out.append(TONE.get(ch, ch))
    s = ''.join(out).lower()
    s = s.replace('ü', 'v')
    s = re.sub(r'[0-9]', '', s)
    return s.strip()


def fetch_unihan():
    """下载并解出 Unihan_Readings.txt（带本地缓存）。"""
    if not os.path.isdir(CACHE_DIR):
        os.makedirs(CACHE_DIR, exist_ok=True)
    if not os.path.exists(CACHE_ZIP) or os.path.getsize(CACHE_ZIP) < 1000000:
        import urllib.request
        print('[下载] %s' % UNIHAN_URL)
        req = urllib.request.Request(UNIHAN_URL, headers={'User-Agent': 'hanzi-timeline-build/1.0'})
        with urllib.request.urlopen(req, timeout=180) as r, open(CACHE_ZIP, 'wb') as fh:
            fh.write(r.read())
    with zipfile.ZipFile(CACHE_ZIP) as z:
        with z.open('Unihan_Readings.txt') as fh:
            return fh.read().decode('utf-8', 'replace')


def parse_mandarin(text):
    """U+6728\tkMandarin\tmù  →  {'木': ['mù']}"""
    out = {}
    for line in text.splitlines():
        if line.startswith('#') or '\tkMandarin\t' not in line:
            continue
        code, _tag, val = line.split('\t', 2)
        try:
            ch = chr(int(code[2:], 16))
        except ValueError:
            continue
        reads = [v for v in val.strip().split(' ') if v and v not in ('', ' ')]
        if reads:
            out[ch] = reads
    return out


def collect_chars():
    idx = json.load(open(CHAIN_INDEX, encoding='utf-8'))
    bases, variants = [], []
    for c in idx['chars']:
        ch = c['char']
        if ch not in bases:
            bases.append(ch)
        for v in (c.get('variants') or []):
            if v and v not in bases and v not in variants:
                variants.append(v)
    for v in ALIASES:
        if v not in bases and v not in variants:
            variants.append(v)
    return bases, variants


def build():
    bases, variants = collect_chars()
    mandarin = parse_mandarin(fetch_unihan())

    syl = {}
    missing = []
    order = []
    for ch in bases + variants:
        reads = mandarin.get(ch)
        if not reads:
            missing.append(ch)
            continue
        base = ALIASES.get(ch, ch)
        is_base = 1 if ch in bases else 0
        order.append((ch, reads, base, is_base))
        for r in reads:
            k = toneless(r)
            if not k:
                continue
            entry = [ch, r, base, is_base]
            syl.setdefault(k, [])
            if entry not in syl[k]:
                syl[k].append(entry)

    # 排序：已收录的简体键优先，其次按码位；同一音节内去重
    for k in syl:
        seen, arr = set(), []
        for e in sorted(syl[k], key=lambda x: (0 if x[3] else 1, ord(x[0][0]))):
            if e[0] in seen:
                continue
            seen.add(e[0])
            arr.append(e)
        syl[k] = arr

    # lv → lu 别名键（让 lu 也能查到 lü 系）
    for k in list(syl.keys()):
        if 'v' in k:
            alias = k.replace('v', 'u')
            if alias not in syl:
                syl[alias] = syl[k]

    data = {
        'generated_by': 'scripts/build_pinyin.py',
        'source': 'Unicode Unihan kMandarin（%s）' % UNIHAN_URL,
        'note': '只收录本站实际有数据的字；key 为去声调拼音（ü 记作 v），'
                'value 为 [字, 带声调拼音, 对应简体键, 是否简体键]。',
        'count': {'chars': len(order), 'syllables': len(syl), 'missing': missing},
        'syl': dict(sorted(syl.items())),
    }
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(',', ':'))
        fh.write('\n')
    print('[写出] %s' % OUT)
    print('[统计] 字 %d / 音节 %d / 无读音 %d' % (len(order), len(syl), len(missing)))
    if missing:
        print('[无读音] ' + ''.join(missing))
    for probe in ('mu', 'ren', 'xue', 'jin', 'ma', 'lv', 'li'):
        got = syl.get(probe, [])
        print('  %-5s → %s' % (probe, ' '.join('%s(%s)' % (e[0], e[1]) for e in got)))


def check():
    if not os.path.exists(OUT):
        print('[缺失] 还没有生成 %s' % OUT)
        return 1
    d = json.load(open(OUT, encoding='utf-8'))
    idx = json.load(open(CHAIN_INDEX, encoding='utf-8'))
    bases = [c['char'] for c in idx['chars']]
    have = set()
    for arr in d['syl'].values():
        for e in arr:
            have.add(e[0])
    lack = [b for b in bases if b not in have]
    print('[校验] 音节 %d；简体键 %d 个，其中无拼音 %d 个%s'
          % (len(d['syl']), len(bases), len(lack), ('：' + ''.join(lack)) if lack else ''))
    return 0 if not lack else 1


if __name__ == '__main__':
    if '--check' in sys.argv:
        sys.exit(check())
    build()
