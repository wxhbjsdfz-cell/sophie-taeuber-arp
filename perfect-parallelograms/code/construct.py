#!/usr/bin/env python3
"""Construct three perfect, mutually shape-disjoint k-tile square layouts.

Positive t uses a transposed T_t, negative t uses T_t. The horizontal
scale is |t|/k in both cases. All coordinates are rational or integral.
"""
from __future__ import annotations

import argparse
import csv
from fractions import Fraction as F
import json
from math import lcm
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED_SIDE = 4435200


def require(ok, message):
    if not ok:
        raise ValueError(message)


def seed():
    with (ROOT/'data'/'seed24.csv').open(newline='', encoding='ascii') as f:
        rows = list(csv.DictReader(f))
    return [tuple(F(int(t[k]), SEED_SIDE) for k in ('x', 'y', 'width', 'height'))
            for t in rows]


def column(signed_t, k, offset, base, flips=0):
    """Read the recursion outside in, avoiding a copy of every intermediate square."""
    t = abs(signed_t)
    require(t >= 24, 'each column must contain at least 24 rectangles')
    width, height = F(t, k), F(1)
    x0, y0 = offset, F(0)
    transpose = signed_t > 0
    for j in range(t, 24, -1):
        flip = flips & 1
        flips >>= 1
        if transpose:
            strip = height/j
            height -= strip
            yield x0, y0 if flip else y0+height, width, strip
            if flip:
                y0 += strip
        else:
            strip = width/j
            width -= strip
            yield x0 if flip else x0+width, y0, strip, height
            if flip:
                x0 += strip
        transpose = not transpose
    for x, y, w, h in base:
        if transpose:
            x, y, w, h = y, x, h, w
        yield x0+width*x, y0+height*y, width*w, height*h


def board(parts, k, base, flips=0):
    offset = F(0)
    for t in parts:
        yield from column(t, k, offset, base, flips)
        flips >>= abs(t)-24
        offset += F(abs(t), k)
    require(offset == 1, 'column counts do not add to k')


def recipe(k):
    require(type(k) is int and k >= 51, 'the construction covers all k >= 51')
    if k < 117:
        with (ROOT/'data'/'recipes.csv').open(newline='', encoding='ascii') as f:
            for row in csv.DictReader(f):
                if int(row['k']) == k:
                    return [list(map(int, row[c].split())) for c in 'ABC']
        raise ValueError('missing small recipe')
    if k % 2 == 0:
        # W383 and W385 share a height. Shift the short columns in those cases.
        z = 20 if k in (412, 414) else 0
        return [[t+z, k-t-z] for t in (27, 29, 31)]
    # The second fixed set prevents any product of two distinct small
    # column counts from being exactly k.
    z = 20 if k in (449, 451) or 781 <= k <= 1521 else 0
    return [[a+z, b+z, k-a-b-2*z] for a, b in ((27, 37), (31, 35), (29, 39))]


def build(k, panels=None, flips=0):
    parts = recipe(k) if panels is None else panels
    base = seed()
    require(type(k) is int and k > 0 and parts, 'invalid number of tiles or squares')
    require(type(flips) is int and flips >= 0, 'invalid flip mask')
    squares = []
    for row in parts:
        squares.append(list(board(row, k, base, flips)))
        flips >>= sum(abs(t)-24 for t in row)
    require(not flips, 'more flip bits than strip choices')
    side = 1
    for square in squares:
        for tile in square:
            for r in tile:
                side = lcm(side, r.denominator)
    def scale(r):
        return (side//r.denominator) * r.numerator
    coords = [[[scale(z) for z in tile] for tile in square] for square in squares]
    require(side*side % k == 0, 'nonintegral area')
    return dict(k=k, side=side, columns=parts, triangle_area=2*side*side//k, squares=coords)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('k', type=int, help='pieces per square, at least 51 for the three-square theorem')
    ap.add_argument('--out', type=Path, help='write full integer coordinates as JSON')
    ap.add_argument('--flips', type=lambda v: int(v, 0), default=0,
                    help='binary strip choices, from the outermost strip of the first column')
    ap.add_argument('--family', type=Path, help='use a list of column plans from family.py')
    ap.add_argument('--take', nargs='+', type=int, help='zero-based row indices within that family')
    ap.add_argument('--plan', action='store_true', help='only list column counts, for very large k')
    args = ap.parse_args()
    k = args.k
    if args.family is not None:
        obj = json.loads(args.family.read_text(encoding='ascii'))
        require(obj['k'] == k, 'wrong family size')
        panels = obj['columns']
        if args.take is not None:
            require(all(0 <= i < len(panels) for i in args.take), 'invalid row')
            panels = [panels[i] for i in args.take]
    else:
        require(args.take is None, '--take needs --family')
        panels = recipe(k)
    print('Column counts:', panels)
    if args.plan:
        return
    # Python 3.11+ limits decimal formatting. A side of exponential size
    # can have more than 4300 digits. Data here are produced locally.
    import sys
    if hasattr(sys, 'set_int_max_str_digits'):
        sys.set_int_max_str_digits(0)
    data = build(k, panels, args.flips)
    lengths = {tuple(sorted((w,h))) for square in data['squares'] for _,_,w,h in square}
    require(len(lengths) == k*len(panels), 'repeated shape in proposed packing')
    print(f"{len(panels)} squares, {len(lengths)} different rectangles, side {data['side']}")
    if len(panels) == 3:
        print(f"Hexagon: {3*k} parallelograms, {data['triangle_area']} unit faces each.")
    if args.out:
        args.out.parent.mkdir(exist_ok=True, parents=True)
        args.out.write_text(json.dumps(data, separators=(',', ':'))+'\n', encoding='ascii')


if __name__ == '__main__':
    main()
