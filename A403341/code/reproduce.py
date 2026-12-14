#!/usr/bin/env python3
"""Recompute a lower bound or orbit census. Python 3.10+, standard library only."""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "checks"))
from census import histogram, windows, classes, placements  # noqa: E402
from witness import verify  # noqa: E402

# The first twelve values are the published benchmark. At n=13 enumerate
# precisely the candidates of defect <= 5 with at most 13 pieces.
BENCHMARK = (0, 2, 4, 3, 4, 3, 4, 4, 4, 5, 4, 3, 2)
ENGINES = ("search", "rows")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def images(tiles):
    """The dihedral group permutes all six supports in unison."""
    return {tuple(sorted(tuple(h[(offset + sign*j) % 6] for j in range(6))
                         for h in tiles))
            for sign in (1, -1) for offset in range(6)}


def canonical(tiles):
    return min(images(tiles))


def as_lists(rep):
    return [list(h) for h in rep]


def save(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False,
                                     encoding='utf-8') as tmp:
        json.dump(obj, tmp, ensure_ascii=False, indent=2)
        tmp.write('\n')
    Path(tmp.name).replace(path)


@dataclass(frozen=True)
class Task:
    n: int
    d: int
    a: int
    part: int = 0
    parts: int = 1
    split: int = 0

    @property
    def key(self):
        return f'n{self.n}-d{self.d}-a{self.a}-l{self.split}-{self.part}of{self.parts}'

    def flags(self, engine, enumeration):
        args = [str(ROOT/'build'/engine), str(self.n), str(self.d), '--a', str(self.a)]
        if self.parts > 1:
            args += ['--part', str(self.part), str(self.parts), '--split', str(self.split)]
        if enumeration:
            args.append('--enumerate')
            if self.n == 13:
                args.append('--no-symmetry' if engine == 'search' else '--raw')
        return args


def parse_run(task, lines, enumeration):
    """Limits, missing summaries, misrouted jobs, and false claims fail closed."""
    need(lines, f'{task.key}: empty output')
    last = lines[-1]
    for row in lines:
        need(all(type(row.get(key)) is int and row[key] == getattr(task, key)
                 for key in ('n', 'd', 'a', 'part', 'parts')),
             f'{task.key}: wrong job')
        need(row.get('split', 0) == task.split, f'{task.key}: wrong split depth')
    need(last['status'] in ('sat', 'unsat'), f'{task.key}: incomplete search')
    for key in ('nodes', 'templates'):
        need(type(last[key]) is int and last[key] >= 0, f'{task.key}: invalid {key}')
    if 'levels' in last:
        lev = last['levels']
        need(sum(lev) == last['nodes'] and all(v > 0 for v in lev),
             f'{task.key}: bad node counts')
    if enumeration:
        need(last['covers'] == len(lines)-1 and
             (last['status'] == 'sat') == bool(last['covers']), f'{task.key}: count mismatch')
        for row in lines[:-1]:
            need(row['status'] == 'cover', f'{task.key}: not a cover')
            areas = [size for size, _ in verify(dict(n=task.n, defect=task.d,
                                                       supports=row['supports']))]
            need(min(areas) == task.a, f'{task.key}: wrong minimum')
    else:
        need(len(lines) == 1 and last['status'] == 'unsat',
             f'{task.key}: a cover contradicts the proposed bound: {last}')
    return lines


def run(task, engine, enumeration, cache):
    file = cache / (task.key + '.json') if cache else None
    if file and file.is_file():
        lines = json.loads(file.read_text(encoding='utf-8'))
    else:
        output = subprocess.check_output(task.flags(engine, enumeration), text=True)
        lines = list(map(json.loads, output.splitlines()))
        parse_run(task, lines, enumeration)
        if file:
            save(file, lines)
    return parse_run(task, lines, enumeration)


def combine(parts):
    """Collapse the deterministic prefix counted once per shard."""
    parts = sorted(parts, key=lambda row: row['part'])
    r = parts[0]
    need([x['part'] for x in parts] == list(range(r['parts'])), 'missing or repeated shard')
    for key in ('n', 'a', 'd', 'templates', 'parts', 'split', 'prefix'):
        need(len({x.get(key) for x in parts}) == 1, f'shard mismatch in {key}')
    prefix = r.get('prefix', int(r['nodes'] > 0))
    need(all(x['nodes'] >= prefix for x in parts), 'invalid prefix size')
    total = prefix + sum(x['nodes'] - prefix for x in parts)
    result = dict(a=r['a'], templates=r['templates'], nodes=total)
    if 'levels' in r:
        depth = r.get('split', 0) + 1
        fixed = r['levels'][:depth]
        need(sum(fixed) == prefix and all(x['levels'][:depth] == fixed for x in parts),
             'inconsistent prefix levels')
        size = max(len(x['levels']) for x in parts)
        levels = fixed + [sum(x['levels'][k] for x in parts if len(x['levels']) > k)
                          for k in range(depth, size)]
        need(sum(levels) == total, 'invalid level sum')
        result['levels'] = levels
    return result


def region(n, enumeration):
    if enumeration:
        return (5, 74) if n == 13 else (BENCHMARK[n], 1)
    return (4, 1) if n == 13 else (BENCHMARK[n]-1, 1)


def plan(n, engine, enumeration, parts, split):
    d, floor = region(n, enumeration)
    counts = histogram(n)
    all_windows, _ = windows(n, d, counts)
    reported = json.loads(subprocess.check_output(
        [str(ROOT/'build'/engine), str(n), str(d), '--list'], text=True))
    need(sorted(reported['windows']) == all_windows and reported['classes'] == classes(n),
         f'catalog disagreement at n={n}')
    need(reported['histogram'] == [counts[k] for k in range(6*n*n+1)],
         f'area histogram disagreement at n={n}')
    if engine == 'rows':
        need(reported['placements'] == placements(n), f'placement disagreement at n={n}')
    jobs = []
    for a in all_windows:
        if a < floor:
            continue
        if not enumeration and n == 13 and a in (44, 46, 47) and parts > 1:
            jobs += [Task(n, d, a, i, parts, split) for i in range(parts)]
        else:
            jobs.append(Task(n, d, a))
    return jobs


def assemble(n, engine, enumeration, results):
    d, floor = region(n, enumeration)
    allowed, exact = windows(n, d, histogram(n))
    allowed = [a for a in allowed if a >= floor]
    exact = [a for a in exact if a >= floor]
    need(sorted(results) == allowed, f'wrong set of windows at n={n}')
    reps = set()
    table = []
    for a, runs in sorted(results.items()):
        need(all(r[-1]['a'] == a and r[-1]['n'] == n and r[-1]['d'] == d for r in runs),
             'misrouted area window')
        rec = combine([r[-1] for r in runs])
        need((rec['nodes'] > 0) == (a in exact), f'wrong arithmetic decision at {n},{a}')
        if enumeration:
            actual = [tuple(sorted(map(tuple, row['supports'])))
                      for rows in runs for row in rows[:-1]]
            need(len(actual) == len(set(actual)), f'duplicate cover at {n},{a}')
            unique = {canonical(tiles) for tiles in actual}
            if n == 13:
                raw = set().union(*(images(tiles) for tiles in unique))
                need(set(actual) == raw, 'unreduced search did not produce complete orbits')
                need(all(len(x) == 13 for x in unique), 'unexpected piece count')
            need(not (unique & reps), 'orbit repeated across windows')
            reps.update(unique)
            rec.update(covers=len(actual), orbits=len(unique))
        table.append(rec)
    summary = dict(n=n, d=d, minimum_from=floor, classes=classes(n), placements=placements(n),
                   windows=len(allowed), exact_minima=len(exact),
                   nodes=sum(x['nodes'] for x in table), records=table)
    if enumeration:
        sizes = Counter(map(len, reps))
        summary.update(orbits=len(reps), by_pieces={str(k):v for k,v in sorted(sizes.items())})
    else:
        summary.update(status='unsat')
    return summary, [as_lists(x) for x in sorted(reps)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode', choices=('lower', 'orbits', 'benchmarks'))
    ap.add_argument('--engine', choices=ENGINES, default='search')
    ap.add_argument('--jobs', type=int, default=1, help='concurrent local processes')
    ap.add_argument('--parts', type=int, default=64, help='shards per large window')
    ap.add_argument('--split', type=int, choices=range(4), default=2)
    ap.add_argument('--n', type=int, choices=range(1, 14), help='restrict replay to one side')
    ap.add_argument('--resume', action='store_true', help='use local cache keyed by executable hash')
    ap.add_argument('--out', type=Path, help='also save recomputed summaries in this directory')
    args = ap.parse_args()
    need(args.jobs > 0 and args.parts > 0, 'jobs and parts must be positive')
    enumeration = args.mode == 'orbits'
    mode = args.mode
    if mode == 'lower' and args.n and args.n < 13:
        mode = 'benchmarks'
    need(mode != 'benchmarks' or args.n != 13, 'benchmarks cover sides 1 through 12')
    name = f'{mode}-{args.engine}.json'
    sides = [args.n] if args.n else {
        'lower': [13], 'orbits': range(1, 14), 'benchmarks': range(1, 13)
    }[mode]
    cache = None
    if args.resume:
        digest = hashlib.sha256((ROOT/'build'/args.engine).read_bytes()).hexdigest()
        cache = ROOT/'build'/'cache'/digest/mode
    summaries, reps = {}, {}
    for n in sides:
        todo = plan(n, args.engine, enumeration, args.parts, args.split)
        groups = {}
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            pending = {pool.submit(run, task, args.engine, enumeration, cache):task for task in todo}
            for i, f in enumerate(as_completed(pending), start=1):
                task = pending[f]
                groups.setdefault(task.a, []).append(f.result())
                if i % 10 == 0 or i == len(todo):
                    print(f'n={n}: {i}/{len(todo)} jobs', flush=True)
        summaries[str(n)], reps[str(n)] = assemble(n, args.engine, enumeration, groups)
    outputs = {name:summaries}
    if enumeration:
        outputs['representatives.json'] = reps
    for filename, payload in outputs.items():
        reference = ROOT/'results'/filename
        if args.out:
            need((args.out/filename).resolve() != reference.resolve(), 'choose a separate output folder')
            save(args.out/filename, payload)
        if filename == 'lower-rows.json' and not reference.is_file():
            # The published row log contains a selected subset at D=4.
            # A complete replay nevertheless traverses every window.
            from row_audit import check
            checks, _ = check()
            actual = {r['a']:r for r in payload['13']['records']}
            need(all(actual[a] == r for a,r in checks[4].items()), 'cross-check mismatch')
            print('Complete independent D=4 exclusion. Matched all 64 whole windows in the row log.')
            save(ROOT/'build'/'replay'/filename, payload)
            continue
        data = json.loads(reference.read_text(encoding='utf-8'))
        need(all(value == data[key] for key,value in payload.items()), f'mismatch: {filename}')
        print('Matched', filename)


if __name__ == '__main__':
    main()
