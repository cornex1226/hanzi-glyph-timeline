# -*- coding: utf-8 -*-
"""把 docs/data/evidence_chain.json 拆成「字表 + 单字文件」，供网站按需加载。

产出：
  docs/data/chain/index.json     字表：全局元数据 + 每字摘要（char/variants/total/...）
  docs/data/chain/<字>.json      单字全量：同样的全局元数据 + 该字完整对象

设计要点：
  * 全局元数据（stage_order / certainty_levels / glyph_source / conflicts / duplicate_files …）
    在每个分片里都完整带一份，这样 app.js 只需要「索引 + 当前字」两个请求就能渲染，
    不必等其它字，也不怕以后加字时索引字段不齐。
  * evidence_chain.json 保持原样不动（它是上游合并脚本的产物），本脚本是它之后的规范化一步。
  * 不写死全局键名：除 chars 外的所有顶层键一律原样复制。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'docs', 'data', 'evidence_chain.json')
OUT = os.path.join(ROOT, 'docs', 'data', 'chain')


def char_summary(c):
    stages = c.get('stages') or []
    commons = sum(len(s.get('glyph_images') or []) for s in stages)
    zdic = len(c.get('zdic_glyphs') or [])
    return {
        'char': c.get('char'),
        'variants': c.get('variants') or [],
        'total': commons + zdic,
        'commons': commons,
        'zdic': zdic,
    }


def main():
    if not os.path.isfile(SRC):
        print('缺少 %s' % SRC)
        return 1
    with open(SRC, encoding='utf-8') as f:
        data = json.load(f)

    chars = data.get('chars') or []
    if not chars:
        print('evidence_chain.json 里没有 chars')
        return 1

    globals_ = {k: v for k, v in data.items() if k != 'chars'}
    os.makedirs(OUT, exist_ok=True)

    # 清理旧分片（避免删字后留下孤儿文件）
    for name in os.listdir(OUT):
        if name.endswith('.json') and name != 'index.json':
            os.remove(os.path.join(OUT, name))

    total_imgs = 0
    for c in chars:
        s = char_summary(c)
        total_imgs += s['total']
        payload = dict(globals_)
        payload['chars'] = [c]
        payload['chain_fragment'] = {
            'char': s['char'],
            'note': '本文件是 docs/data/chain/<字>.json 单字分片，全局元数据与 index.json 同源。',
        }
        with open(os.path.join(OUT, s['char'] + '.json'), 'w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False, separators=(',', ':'))

    index = dict(globals_)
    index['chars'] = [char_summary(c) for c in chars]
    index['chain_layout'] = {
        'index': 'docs/data/chain/index.json',
        'char_pattern': 'docs/data/chain/<字>.json',
        'note': '网站启动时只读 index.json 拿字表与全局元数据；选中某字时才按需读该字分片。',
        'chars': len(chars),
        'glyph_images_total': total_imgs,
    }
    with open(os.path.join(OUT, 'index.json'), 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False, indent=1)

    # 统计
    idx_size = os.path.getsize(os.path.join(OUT, 'index.json'))
    frag_sizes = [os.path.getsize(os.path.join(OUT, c.get('char') + '.json')) for c in chars]
    print('索引 %d 字 / %d 张字形' % (len(chars), total_imgs))
    print('index.json          %8d B' % idx_size)
    print('单字分片 %2d 个，%8d ~ %8d B，合计 %d B' %
          (len(frag_sizes), min(frag_sizes), max(frag_sizes), sum(frag_sizes)))
    for s in [char_summary(c) for c in chars]:
        print('  %s  %3d 形 (Commons %3d / 汉典 %3d)' % (s['char'], s['total'], s['commons'], s['zdic']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
