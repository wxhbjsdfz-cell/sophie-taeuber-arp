#!/usr/bin/env python3
"""Check published constructions and log consistency without replaying the large trees."""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
import re
import sys

from census import classes, histogram, multiplicities, placements, windows
from witness import verify

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'code'))
from reproduce import (Task, canonical, combine, images,  # noqa: E402
                       need, parse_run, region)

# Number of orbits per number of pieces in the manuscript. The final side
# ranges only over defect <= 5 with at most 13 pieces.
TABLE = [None, {3: 1}, {4: 7, 6: 13}, {7: 9}, {10: 8}, {4: 1}, {15: 32},
         {6: 2, 9: 1}, {10: 1, 11: 1}, {8: 2, 13: 141}, {13: 14}, {3: 1},
         {4: 1}, {13: 2}]


def load(name):
    return json.loads((ROOT/name).read_text(encoding='utf-8'))


def edges_area(h):
    x, s, y, u, t, v = h
    w, b = x+u, y+v
    p, q = u+v-t, x+y-s
    need(0 <= min(p, q) <= max(p, q) <= min(w, b), 'invalid clip')
    return (w-p, b-q, q, w-q, b-p, p), 2*w*b-p*p-q*q


def checked(tiles, n, d):
    areas = [size for size, _ in verify(dict(supports=tiles, n=n, defect=d))]
    need(all(any(h[i]+k[(i+3) % 6] <= 0 for i in range(6))
             for h, k in combinations(tiles, 2)), 'unseparated pair')
    need(areas == [edges_area(h)[1] for h in tiles], 'area discrepancy')
    return min(areas)


def labeled():
    paper = (ROOT/'paper'/'shared.tex').read_text(encoding='utf-8')
    table = paper.split(r'\newcommand{\tiletable}', 1)[1].split(r'\bottomrule', 1)[0]
    lines = [line for line in table.splitlines() if line.count('&') == 3]
    need(len(lines) == 15, 'wrong length of Table 1')
    orbits = set()
    for case in 'ab':
        obj = load(f'witnesses/n13-{case}.json')
        tiles = obj['supports']
        need(obj['n'] == 13 and obj['defect'] == 5 and len(tiles) == 13, 'board or defect')
        need(checked(tiles, 13, 5) == 75, 'minimum in Table 1')
        for i, h in enumerate(tiles):
            second = case == 'b' and i in (4, 5)
            row = lines[i+9 if second else i]
            label = chr(ord('A') + i)
            if second:
                label = r"\(\mathrm " + label + r"'\)"
            data = [int(x) for x in re.findall(r'-?[0-9]+', row)]
            e, a = edges_area(h)
            need(row.split('&')[0].strip() == label and data == [*h, *e, a],
                 f'bad table row {label}')
        need(len(images(tiles)) == 12, 'nontrivial stabilizer')
        orbits.add(canonical(tiles))
    need(len(orbits) == 2, 'labeled examples equivalent')
    return orbits


def per_area(n, reps):
    d, _ = region(n, True)
    by_min = defaultdict(list)
    ordered = []
    for tiles in reps:
        a = checked(tiles, n, d)
        key = canonical(tiles)
        need(tuple(map(tuple, tiles)) == key, f'n={n}: noncanonical list')
        ordered.append(key)
        by_min[a].append(key)
    need(ordered == sorted(set(ordered)), f'n={n}: repeated or unsorted orbit')
    need(Counter(map(len, reps)) == TABLE[n], f'n={n}: wrong counts by number of pieces')
    return by_min


def template_counts(n):
    """Counts for each size with a specified positive outgoing edge."""
    sizes = Counter()
    for w in range(1, 2*n+1):
        for b in range(1, 2*n+1):
            for p in range(min(w-1, b)+1):
                for q in range(min(w, b)+1):
                    if w+b-p-q <= 2*n and w+b-min(p, q) <= 3*n:
                        sizes[2*w*b-p*p-q*q] += 1
    return sizes


def receipt(n, engine, summary, solutions=None):
    enumeration = solutions is not None
    d, floor = region(n, enumeration)
    hist = histogram(n)
    live, exact = [[a for a in seq if a >= floor] for seq in windows(n, d, hist)]
    table = summary['records']
    expected = dict(n=n, d=d, minimum_from=floor, classes=classes(n),
                    placements=placements(n), windows=len(live), exact_minima=len(exact),
                    nodes=sum(r['nodes'] for r in table))
    if enumeration:
        expected.update(orbits=sum(TABLE[n].values()),
                        by_pieces={str(k): v for k, v in TABLE[n].items()})
        need(set(solutions) <= set(exact), 'orbit outside permitted windows')
    else:
        expected.update(status='unsat')
    label = f'{engine} n={n} d={d}'
    need(summary == dict(expected, records=table), f'{label}: summary')
    need([r['a'] for r in table] == live, f'{label}: wrong area windows')
    sizes = template_counts(n)
    for r in table:
        a, nodes = r['a'], r['nodes']
        tag = f'{label} a={a}'
        vectors = multiplicities(n, a, d, hist)
        need(bool(vectors) == (a in exact) == (nodes > 0), f'{tag}: arithmetic test')
        count = sum(sizes[a+i] for i in range(d+1) if any(v[i] for v in vectors))
        need(r['templates'] == count, f'{tag}: templates')
        need(type(nodes) is int and nodes >= 0, f'{tag}: node count')
        if engine == 'search':
            levels = r['levels']
            need((not levels or levels[0] == 1) and all(v > 0 for v in levels)
                 and len(levels) <= 1+(6*n*n)//a and sum(levels) == nodes, f'{tag}: levels')
        if enumeration:
            orbits = solutions.get(a, [])
            raw = sum(len(images(tiles)) for tiles in orbits)
            need(r['orbits'] == len(orbits) <= r['covers'] <= raw, f'{tag}: counts')
            if n == 13:
                need(r['covers'] == raw, 'incomplete orbit in unrestricted symmetry mode')
    return {r['a']: r for r in table}


def subdivisions(engine, records):
    specs = {'search': {44: (256, 0)}}[engine]
    path = ROOT/'results'/f'parts-{engine}.jsonl'
    parts = defaultdict(list)
    for row in map(json.loads, path.read_text(encoding='utf-8').splitlines()):
        a = row['a']
        k, depth = specs[a]
        task = Task(13, 4, a, row['part'], k, depth)
        parse_run(task, [row], False)
        parts[a].append(row)
    need(set(specs) == set(parts), f'{engine}: missing subdivision')
    for a, runs in parts.items():
        need(combine(runs) == records[a], f'{engine}: invalid part totals for {a}')


def main():
    expected = labeled()
    reps = load('results/representatives.json')
    sides = {str(n) for n in range(1, 14)}
    need(set(reps) == sides, 'wrong sides')
    need({canonical(x) for x in reps['13']} == expected, 'wrong illustrated partitions')
    solutions = {int(n): per_area(int(n), group) for n, group in reps.items()}
    print(f"Checked Table 1 and {sum(map(len, reps.values()))} distinct orbit representatives.")
    for engine in ('search', 'rows'):
        orbits = load(f'results/orbits-{engine}.json')
        need(set(orbits) == sides, f'{engine}: missing orbit table')
        for n in range(1, 14):
            receipt(n, engine, orbits[str(n)], solutions[n])
        bench = load(f'results/benchmarks-{engine}.json')
        need(set(bench) == sides-{'13'}, f'{engine}: missing benchmark')
        for n in range(1, 13):
            receipt(n, engine, bench[str(n)])
    lower = load('results/lower-search.json')
    need(set(lower) == {'13'}, 'wrong exclusion side')
    records = receipt(13, 'search', lower['13'])
    subdivisions('search', records)
    print(f"search: {len(records)} lower-bound windows, {lower['13']['nodes']:,} nodes.")
    print('Log consistency checks passed. Reproduce the searches separately to verify exhaustion.')


if __name__ == '__main__':
    main()
