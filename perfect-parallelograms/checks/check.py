#!/usr/bin/env python3
"""Validate the seed, square rectangles and axial hexagon with exact integer arithmetic.

This checker does not import the generator, use the strip formulas or rasterize
the (potentially enormous) hexagon. It can also check more than three squares.
"""
from __future__ import annotations

import argparse
import csv
from itertools import combinations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAYS = ((1, 0), (-1, 1), (0, -1))


def need(ok, text):
    if not ok:
        raise ValueError(text)


def seed():
    with (ROOT/'data'/'seed24.csv').open(encoding='ascii') as f:
        rows = [[int(v) for v in r[1:]] for r in list(csv.reader(f))[1:]]
    return rows


def check_board(tiles, n, k, seen):
    need(len(tiles) == k, 'incorrect number of rectangles')
    events = []
    total = 0
    for i, rect in enumerate(tiles):
        need(len(rect) == 4 and all(type(z) is int for z in rect), 'nonintegral rectangle')
        x, y, w, h = rect
        need(0 <= x < x+w <= n and 0 <= y < y+h <= n, 'rectangle outside square')
        need(w*h*k == n*n, 'wrong area')
        total += w*h
        shape = min(w, h), max(w, h)
        need(shape not in seen, f'repeated unordered dimensions {shape}')
        seen.add(shape)
        events.extend([(x, 1, i), (x+w, -1, i)])
    need(total == n*n, 'wrong sum of areas')
    # Sort ends before starts. Half-open intervals may touch at endpoints.
    active = {}
    for _, sign, i in sorted(events):
        if sign < 0:
            del active[i]
            continue
        _, y, _, h = tiles[i]
        need(all(y+h <= low or high <= y for low, high in active.values()),
             'square overlap')
        active[i] = y, y+h
    need(not active, 'bad sweep')


def polygon(i, rect):
    x, y, w, h = rect
    a, b = RAYS[i], RAYS[(i+1) % 3]
    return [(r*a[0]+s*b[0], r*a[1]+s*b[1])
            for r, s in ((x,y), (x+w,y), (x+w,y+h), (x,y+h))]


def forms(x, y):
    return x, x+y, y, -x, -x-y, -y


def check_hex(boards, n, k, unit_area):
    """Project directly and check every pair of polygons by separating lines."""
    need(type(unit_area) is int and unit_area*3*k == 6*n*n, 'wrong hexagon total')
    seen = set()
    bounds = []
    for i, square in enumerate(boards):
        for rect in square:
            poly = polygon(i, rect)
            edges = list(zip(poly, poly[1:]+poly[:1]))
            area = sum(x*v-y*u for (x,y),(u,v) in edges)
            need(area == unit_area, 'wrong signed face area')
            lengths = []
            for (x,y), (u,v) in edges:
                a, b = u-x, v-y
                need(a*b*(a+b) == 0, 'off-lattice direction')
                lengths.append(max(abs(a), abs(b)))
            need(lengths[:2] == lengths[2:], 'invalid parallelogram')
            key = tuple(sorted(lengths[:2]))
            need(key not in seen, 'congruent parallelograms')
            seen.add(key)
            H = tuple(map(max, zip(*(forms(x, y) for x, y in poly))))
            need(max(H) <= n, 'outside hexagon')
            bounds.append(H)
    for u, v in combinations(bounds, 2):
        need(any(u[i]+v[(i+3) % 6] <= 0 for i in range(6)), 'hexagon overlap')


def verify(obj, project=True):
    k, n, boards = obj['k'], obj['side'], obj['squares']
    need(type(n) is int and n > 0 and type(k) is int and k >= 2, 'invalid parameters')
    need(len(boards) > 0, 'no square')
    seen = set()
    for square in boards:
        check_board(square, n, k, seen)
    if project and len(boards) == 3:
        check_hex(boards, n, k, obj['triangle_area'])
    return len(seen)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('files', type=Path, nargs='*')
    ap.add_argument('--squares-only', action='store_true', help='skip the quadratic axial check')
    ap.add_argument('--large-integers', action='store_true',
                    help='allow long decimal literals in locally generated certificates')
    args = ap.parse_args()
    if args.large_integers:
        import sys
        if hasattr(sys, 'set_int_max_str_digits'):
            sys.set_int_max_str_digits(0)
    check_board(seed(), 4435200, 24, set())
    print('The 24-tile starting square is valid.')
    for file in args.files or sorted((ROOT/'data').glob('hex-k*.json')):
        obj = json.loads(file.read_text(encoding='ascii'))
        count = verify(obj, not args.squares_only)
        print(f"{file.name}: side {obj['side']}, {count} noncongruent tiles, defect 0.")


if __name__ == '__main__':
    main()
