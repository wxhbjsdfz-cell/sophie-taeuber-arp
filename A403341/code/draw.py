#!/usr/bin/env python3
"""Generate the two vector plates from the verified lattice data."""
from pathlib import Path
import json
import math
import os
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Polygon

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'checks'))
from witness import hull, vertices, verify  # noqa: E402

INK = "#132f42"
RED = "#b02d25"
SEA = {75: "#b4d8ea", 76: "#95cfcf", 77: "#cae4e3",
       78: "#b8c9e7", 79: "#e2edf5", 80: "#f1f4ec"}
SUN = {80: "#f8d18d", 75: "#f4ad94"}
mpl.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42,
                     "svg.fonttype": "path", "svg.hashsalt": "Hexagon13",
                     "text.color": INK, "figure.facecolor": "#ffffff"})
os.environ.setdefault('SOURCE_DATE_EPOCH', '0')


def xy(v):
    x, y = v
    return x + y/2, y*math.sqrt(3)/2


def center(poly):
    weighted = []
    for (x, y), (u, v) in zip(poly, poly[1:] + poly[:1]):
        weight = x*v - y*u
        weighted.append((weight, (x+u)*weight, (y+v)*weight))
    a, bx, by = map(sum, zip(*weighted))
    return xy((bx/(3*a), by/(3*a)))


def grid(n):
    points = vertices(n)
    for v in sorted(points):
        for i, j in [(1, 0), (0, 1), (1, -1)]:
            u = (v[0]+i, v[1]+j)
            if u in points:
                yield xy(v), xy(u)


def plate(ax, tag):
    data = json.loads((root/'witnesses'/f'n13-{tag}.json').read_text())
    pieces = verify(data)
    n = data['n']
    ax.set_aspect('equal')
    ax.set_axis_off()
    ax.set_xlim(-13.35, 13.35)
    ax.set_ylim(-11.65, 11.65)
    ax.text(-12.94, 10.65, '('+tag+')', ha='left', va='top', fontsize=9,
            fontweight='bold')
    for i, (a, poly) in enumerate(pieces):
        name = chr(65+i)
        color = SUN[a] if name in 'EF' else SEA[a]
        ax.add_patch(Polygon(list(map(xy, poly)), closed=True, fc=color,
                             ec='none', lw=0, zorder=0))
        x, y = center(poly)
        rot = {'C': -60, 'D': 60, 'H': 60}.get(name, 0)
        if name == 'H':
            x += .06
        ax.text(x, y, f'{name} {a}', rotation=rot, rotation_mode='anchor',
                ha='center', va='center', weight='bold', fontsize=7.65,
                color=INK, zorder=5)
    ax.add_collection(LineCollection(list(grid(n)), linewidths=.22,
                                     color=INK, alpha=.13, zorder=1))
    for a, poly in pieces:
        ax.add_patch(Polygon(list(map(xy, poly)), closed=True, fc='none',
                             ec=INK, lw=.67, joinstyle='round', zorder=2))
    ax.add_patch(Polygon(list(map(xy, hull(vertices(n)))), closed=True, fc='none',
                         ec=INK, lw=1.17, joinstyle='round', zorder=3))
    p, q = (((8,-5), (13,-5)) if tag == 'a' else ((8,-3), (13,-8)))
    ax.plot(*zip(xy(p),xy(q)), color=RED, lw=1.9, solid_capstyle='round', zorder=4)



def sectors():
    """All local ways of covering a maximal run of length one or two."""
    fig = plt.figure(figsize=(6.1, 1.02))
    for i, (run, split, label) in enumerate(((1, False, '60°'), (2, False, '120°'),
                                             (2, True, '60° + 60°'))):
        ax = fig.add_axes((i/3, .01, .33, .98))
        ax.set_aspect('equal')
        ax.set_axis_off()
        ax.set_xlim(-1.1, 3.12)
        ax.set_ylim(-1.09, 1.09)
        pts = [(math.cos(math.radians(90-30*run+60*j)),
                math.sin(math.radians(90-30*run+60*j))) for j in range(7)]
        for k in range(6):
            fill = '#e6e9eb' if k >= run else ('#e8ab61' if split and k else '#73beaf')
            ax.add_patch(Polygon([(0,0), pts[k], pts[k+1]], fc=fill, ec='none'))
            ax.plot(*zip(pts[k], pts[k+1]), color=INK, lw=.65)
            wall = k in (0,run) or (k==1 and split)
            ax.plot([0,pts[k][0]], [0,pts[k][1]], color=INK if wall else '#97a6ae',
                    lw=1.2 if wall else .55, ls='-' if wall or k>=run else ':')
        ax.scatter(0, 0, s=10, color=INK, zorder=4)
        ax.text(1.2, .22, ['(i)', '(ii)', '(iii)'][i], fontsize=9,
                fontweight='bold', va='center', ha='left')
        ax.text(1.2, -.25, label, fontsize=9.5, va='center', ha='left')
    fig.savefig(root/'figures'/'sectors.pdf', metadata={'CreationDate':None,'ModDate':None})
    plt.close(fig)


def main():
    sectors()
    fig = plt.figure(figsize=(6.54, 2.83))
    for i, tag in enumerate(('a','b')):
        plate(fig.add_axes((.51*i, 0, .49, 1)), tag)
    for ext in ('pdf','svg','png'):
        target = root/'figures'/('side13.'+ext)
        metadata = {'Title': 'Two partitions of a side-13 hexagon'}
        if ext == 'pdf':
            metadata['CreationDate'] = None
            metadata['ModDate'] = None
        fig.savefig(target, dpi=300, metadata=metadata)
        if ext == 'svg':
            lines = target.read_text(encoding='utf-8').splitlines()
            target.write_text('\n'.join(x.rstrip() for x in lines)+'\n', encoding='utf-8')
    plt.close(fig)


if __name__ == '__main__':
    main()
