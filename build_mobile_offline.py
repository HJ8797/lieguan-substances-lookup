# -*- coding: utf-8 -*-
"""
生成「单文件离线版」HTML —— 可直接用手机浏览器打开，断网也能读全部内容。

用法：python build_mobile_offline.py
"""
import json
import io
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / 'tools' / 'mobile_offline_template.html'
OUT = ROOT / '列管物质速查-离线版.html'
DATASET = ROOT / 'data' / 'dataset.json'
LEGAL_CANDIDATES = [
    ROOT / 'data' / 'json_backup' / 'legal.json',
    ROOT / 'miniprogram' / 'data' / 'legal.json',
]


def load_legal():
    for p in LEGAL_CANDIDATES:
        if p.is_file():
            with io.open(p, encoding='utf-8') as f:
                return json.load(f)
    # 兜底：从已生成的 JS 模块里抠出字面量
    js = ROOT / 'miniprogram' / 'data' / 'legal.js'
    if js.is_file():
        txt = js.read_text(encoding='utf-8')
        raw = txt.split('module.exports =', 1)[1].strip().rstrip(';')
        return json.loads(raw)
    return {}


def build():
    with io.open(DATASET, encoding='utf-8') as f:
        ds = json.load(f)

    items = []
    for i, it in enumerate(ds['items']):
        items.append({
            'i': i,
            'c': it['cat'],
            'n': it['name_cn'],
            'e': it['name_en'],
            's': it['cas'],
            'a': it['alias'],
            'r': it['ratio'],
            'd': it['listed_date'],
            'b': it['legal_basis'],
            'h': it['hs_code'],
            'k': it.get('chem', ''),
            'q': ','.join(it.get('chem_class') or []),
            't': it.get('detail', ''),
            'x': it.get('extra', ''),
            'lq': it.get('legal_consequence') or None,
            'rl': [{'id': r['id'], 'reason': r['reason']} for r in (it.get('related') or [])],
        })

    from collections import Counter
    chem_tabs = [{'k': k, 'n': v} for k, v in Counter(it.get('chem') or '' for it in ds['items']).items()
                 if v >= 3 and k]

    payload = {
        'v': ds['version'],
        'u': ds['updated'],
        't': ds['total'],
        'c': ds['categories'],
        'n': ds['counts'],
        'cc': chem_tabs,
        'items': items,
    }

    legal = load_legal()

    tpl = TEMPLATE.read_text(encoding='utf-8')
    if '__DATA_JSON__' not in tpl or '__LEGAL_JSON__' not in tpl:
        raise SystemExit('模板缺少 __DATA_JSON__ / __LEGAL_JSON__ 占位符')

    # 紧凑输出：ensure_ascii=False 让中文直接可读，省体积
    html = (tpl
            .replace('__DATA_JSON__', json.dumps(payload, ensure_ascii=False, separators=(',', ':')))
            .replace('__LEGAL_JSON__', json.dumps(legal, ensure_ascii=False, separators=(',', ':'))))

    with io.open(OUT, 'w', encoding='utf-8') as f:
        f.write(html)

    size = OUT.stat().st_size
    print('已生成：%s' % OUT.name)
    print('  数据版本 v%s（%s）  条目 %d 条' % (ds['version'], ds['updated'], ds['total']))
    print('  含别名条目 %d 条' % sum(1 for it in items if it['a']))
    print('  含详情正文 %d 条' % sum(1 for it in items if it['t']))
    print('  含量刑标准 %d 条' % sum(1 for it in items if it['lq']))
    print('  量刑标准包：%s' % ('已内嵌' if legal else '缺失'))
    print('  体积 %.2f MB（%.0f KB）' % (size / 1024 / 1024, size / 1024))
    return OUT


if __name__ == '__main__':
    build()
