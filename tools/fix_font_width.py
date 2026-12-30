#!/usr/bin/env python3
"""字宽修正参考脚本（App 内已自动转换，此脚本仅供离线参考/批量处理）。

逻辑与 App 内 FontConverter 一致：
- 中文：按字形实际宽度/字宽中位数收紧字距，目标占比 0.92，系数下限 0.72
  （治中文分太开）。
- 英文/数字：字形太挤时按字形宽/0.80 放宽字距，上限为原字宽 1.4 倍；
  数字统一等宽（治英文数字贴一块）。

用法：
    pip install fonttools
    # 处理一对文件（主字体 + 苹方 TTC），原地覆盖
    python3 fix_font_width.py 字体名-SFUI.ttf 字体名-PingFangUI.ttc
    # 只处理单个 ttf/ttc
    python3 fix_font_width.py 字体.ttf

注意：SFUI 主字体覆写系统文件时需保持等长 7872452 字节，
脚本处理 SFUI 后会自动补零到该长度（文件名含 -SFUI 时）。
"""
import os, shutil, statistics, sys
from fontTools.ttLib import TTFont, TTCollection

TARGET = 7872452

def is_cjk(cp):
    return (0x3000 <= cp <= 0x30FF or 0x3400 <= cp <= 0x9FFF
            or 0xAC00 <= cp <= 0xD7AF or 0xF900 <= cp <= 0xFAFF
            or 0xFF00 <= cp <= 0xFF60 or cp >= 0x20000)

def compute(font):
    cmap = font.getBestCmap(); glyf = font['glyf']
    ratios, seen = [], set()
    for cp, g in cmap.items():
        if 0x4E00 <= cp <= 0x9FFF and g not in seen:
            seen.add(g); gl = glyf[g]
            if hasattr(gl, 'xMin') and gl.numberOfContours != 0:
                adv = font['hmtx'][g][0]
                if adv > 0: ratios.append((gl.xMax - gl.xMin) / adv)
    r = statistics.median(ratios)
    factor = max(0.72, min(1.0, r / 0.92))
    changes = {}
    digit_desired = []
    for cp in range(0x30, 0x3A):
        if cp in cmap:
            g = cmap[cp]; gl = glyf[g]
            if hasattr(gl, 'xMin'): digit_desired.append((gl.xMax - gl.xMin) / 0.80)
    digit_adv = None
    if digit_desired:
        old = [font['hmtx'][cmap[cp]][0] for cp in range(0x30, 0x3A) if cp in cmap]
        if max(digit_desired) > max(old):
            digit_adv = min(max(digit_desired), max(old) * 1.4)
    for cp, g in cmap.items():
        if g in changes: continue
        adv = font['hmtx'][g][0]
        if adv <= 0: continue
        if is_cjk(cp):
            if factor < 0.999: changes[g] = (adv, max(1, round(adv * factor)))
        elif 0x21 <= cp <= 0x24F:
            if 0x30 <= cp <= 0x39 and digit_adv:
                changes[g] = (adv, round(digit_adv))
            else:
                gl = glyf[g]
                if hasattr(gl, 'xMin') and gl.numberOfContours != 0:
                    desired = (gl.xMax - gl.xMin) / 0.80
                    if desired > adv: changes[g] = (adv, round(min(desired, adv * 1.4)))
    return r, factor, changes

def main(paths):
    # 以第一个文件算字宽变化，其余文件按比例同步（主字体/苹方成对时用）
    first = TTFont(paths[0])
    r, factor, changes = compute(first)
    print(f'中文字形占比中位数={r:.3f} 收紧系数={factor:.3f} 改动字形={len(changes)}')
    for g, (old, new) in changes.items():
        first['hmtx'][g] = (new, first['hmtx'][g][1])
    first['hhea'].advanceWidthMax = max(a for a, _ in first['hmtx'].metrics.values())
    tmp = paths[0] + '.tmp'
    first.save(tmp)
    if '-SFUI' in os.path.basename(paths[0]):
        data = open(tmp, 'rb').read()
        assert len(data) <= TARGET, f'SFUI 处理后 {len(data)} > {TARGET}'
        open(paths[0], 'wb').write(data + b'\0' * (TARGET - len(data)))
        os.remove(tmp)
    else:
        shutil.move(tmp, paths[0])
    for path in paths[1:]:
        coll = TTCollection(path, lazy=True)
        for f in coll.fonts:
            h = f['hmtx']
            for g, (old, new) in changes.items():
                if g in h.metrics:
                    adv, lsb = h[g]
                    h[g] = (max(1, round(adv * new / old)), lsb)
            f['hhea'].advanceWidthMax = max(a for a, _ in h.metrics.values())
        tmp = path + '.tmp'
        coll.save(tmp); shutil.move(tmp, path)
        print(f'{path} 已同步字宽')

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    main(sys.argv[1:])
