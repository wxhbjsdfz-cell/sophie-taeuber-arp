#!/usr/bin/env python3
"""Recheck the explicitly scoped second-search log. This never infers a full D=4 exclusion."""
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'code'))
from reproduce import Task, combine, histogram, need, parse_run, run, windows  # noqa: E402

LOG = ROOT/'results'/'cross-rows.jsonl'
SAMPLE = tuple(range(16)) + tuple(range(64, 96))


def tasks():
    sizes = histogram(13)
    for d in (3, 4):
        possible, _ = windows(13, d, sizes)
        for a in possible:
            if d == 4 and a == 44:
                for i in SAMPLE:
                    yield Task(13, 4, 44, i, 384, 2)
            elif d == 4 and a == 47:
                for i in range(64):
                    yield Task(13, 4, 47, i, 64)
            else:
                yield Task(13, d, a)


def normalized(row):
    """Keep mathematical fields shared by the first and release builds."""
    keys = ('n', 'a', 'd', 'part', 'parts', 'templates', 'nodes', 'status')
    out = {k:row[k] for k in keys}
    if row.get('split', 0):
        out.update(split=row['split'], prefix=row['prefix'])
    return out


def check():
    expected = list(tasks())
    lines = list(map(json.loads, LOG.read_text(encoding='utf-8').splitlines()))
    need(len(lines) == len(expected), 'wrong number of cross-checks')
    inputs = defaultdict(list)
    for task, row in zip(expected, lines):
        parse_run(task, [row], False)
        inputs[task.d, task.a].append(row)
    sample = inputs.pop((4, 44))
    need(all(r['prefix'] == 2605 and r['nodes'] >= 2605 and r['templates'] == 181
             for r in sample), 'inconsistent sample')
    subtotal = 2605 + sum(r['nodes']-2605 for r in sample)
    totals = {3:{}, 4:{}}
    for (d, a), runs in inputs.items():
        totals[d][a] = combine(runs)
    for d, group in totals.items():
        possible, exact = windows(13, d, histogram(13))
        need(set(group) == set(possible)-({44} if d == 4 else set()), 'area coverage')
        need(all((r['nodes'] > 0) == (a in exact) for a, r in group.items()), 'area decision')
    return totals, subtotal


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--replay', action='store_true', help='rerun every logged search')
    ap.add_argument('--resume', action='store_true')
    ap.add_argument('--jobs', type=int, default=1)
    args = ap.parse_args()
    totals, sample = check()
    for d, group in totals.items():
        print(f"D={d}: {len(group)} complete windows, {sum(r['nodes'] for r in group.values()):,} nodes.")
    print(f'D=4 a=44: sample of {len(SAMPLE)}/384 shards, {sample:,} nodes. Partial check only.')
    if args.replay:
        cache = None
        if args.resume:
            binary = hashlib.sha256((ROOT/'build'/'rows').read_bytes()).hexdigest()
            cache = ROOT/'build'/'cache'/binary/'lower'
        logs = list(map(json.loads, LOG.read_text(encoding='utf-8').splitlines()))
        def replay(task):
            return normalized(run(task, 'rows', False, cache)[0])
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            for i, (observed, saved) in enumerate(zip(pool.map(replay, tasks()), logs), 1):
                need(observed == normalized(saved), f'cross-check mismatch on line {i}')
                if i % 10 == 0:
                    print(f'{i}/{len(logs)} jobs', flush=True)
        print('All documented row searches reproduced.')


if __name__ == '__main__':
    main()
