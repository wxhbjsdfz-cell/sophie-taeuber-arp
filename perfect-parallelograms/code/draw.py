#!/usr/bin/env python3
"""Vector plates for the two checked integer certificates."""
import json
import math
import os
from pathlib import Path
import sys

import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'checks'))
from check import polygon, verify  # noqa: E402

os.environ.setdefault('SOURCE_DATE_EPOCH','0')
mpl.rcParams.update({'font.family':'DejaVu Sans', 'pdf.fonttype':42,
                     'svg.fonttype':'path', 'svg.hashsalt':'ThreeSquares'})
INK = '#122f41'
COLORS = [
    ['#d6efec','#51aba6','#a2d5ce','#e7f6ee','#82c4bd','#c3e6dd'],
    ['#e1eaf6','#a3bce1','#c4d8eb','#86add7','#b7c8e2','#d1e1f1'],
    ['#f8d9af','#ebb069','#fbe8d6','#f6ca8d','#f8dfbd','#f3bf83'],
]


def xy(pt, n):
    x,y = pt
    return ((2*x+y)/(2*n), y/n*math.sqrt(3)/2)


def paint(ax, pts, fill, width):
    ax.add_patch(Polygon(pts, closed=True, facecolor=fill, edgecolor=INK,
                         linewidth=width, joinstyle='round'))


def save(fig, name, extensions):
    for ext in extensions:
        props = {'Title': 'Perfect square layouts and a parallelogram partition'}
        if ext == 'pdf':
            props.update(CreationDate=None, ModDate=None)
        target = ROOT/'figures'/(name+'.'+ext)
        fig.savefig(target, metadata=props, dpi=300)
        if ext == 'svg':
            lines = target.read_text(encoding='utf-8').splitlines()
            target.write_text('\n'.join(x.rstrip() for x in lines)+'\n', encoding='utf-8')
    plt.close(fig)


def render(data):
    k, n = data['k'], data['side']
    count = verify(data)
    assert count == 3*k
    hexagon = plt.figure(figsize=(5.4, 4.70))
    he = hexagon.add_axes((0, 0, 1, 1))
    he.set_aspect('equal')
    he.set_axis_off()
    he.set_xlim(-1.015, 1.015)
    he.set_ylim(-.883, .883)
    strip = plt.figure(figsize=(6.48, 2.32))
    for i, rects in enumerate(data['squares']):
        sq = strip.add_axes((.007+i*.337, .112, .31, .874))
        sq.set_aspect('equal')
        sq.set_axis_off()
        sq.set_xlim(-.01, 1.01)
        sq.set_ylim(-.01, 1.01)
        for j, rect in enumerate(rects):
            color = COLORS[i][(5*j+j//7) % 6]
            pts = [xy(p,n) for p in polygon(i,rect)]
            paint(he, pts, color, .38)
            x,y,w,h = rect
            paint(sq, [(x/n,y/n),((x+w)/n,y/n),((x+w)/n,(y+h)/n),(x/n,(y+h)/n)],
                  color, .30)
        paint(he,[xy(p,n) for p in polygon(i,[0,0,n,n])],'none',1.10)
        paint(sq,[(0,0),(1,0),(1,1),(0,1)],'none',.85)
        offset = 0
        for t in data['columns'][i][:-1]:
            offset += abs(t)
            sq.plot([offset/k]*2,[0,1],color=INK,lw=.95)
        label = str(tuple(data['columns'][i])).replace(',)',')').replace('-','−')
        sq.text(.5,-.115,'ABC'[i]+'     '+label,fontsize=9,ha='center',color=INK)
    save(hexagon, f'hex-k{k}', ('pdf','svg','png'))
    save(strip, f'boards-k{k}', ('pdf','png'))


if __name__ == '__main__':
    (ROOT/'figures').mkdir(exist_ok=True)
    for file in sorted((ROOT/'data').glob('hex-k*.json')):
        render(json.loads(file.read_text(encoding='ascii')))
