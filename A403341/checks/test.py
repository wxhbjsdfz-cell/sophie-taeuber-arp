#!/usr/bin/env python3
"""Short regression tests for both engines, including deliberately bad inputs."""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'code'))
from reproduce import (ENGINES, Task, assemble, combine, images,  # noqa: E402
                       parse_run, plan, run, verify)


def invoke(args):
    return list(map(json.loads, subprocess.check_output(args, text=True).splitlines()))


def reps(n):
    return json.loads((ROOT/'results'/'representatives.json').read_text())[str(n)]


class Checks(unittest.TestCase):
    def test_catalogs(self):
        for n in range(1, 14):
            for enum in (True, False):
                self.assertEqual(*(plan(n, e, enum, 1, 0) for e in ENGINES))

    def test_small_enumerations(self):
        for n in (1, 2, 3):
            reference = reps(n)
            raw = set().union(*(images(x) for x in reference))
            for engine in ENGINES:
                groups, uncut = {}, []
                for t in plan(n, engine, True, 1, 0):
                    args = t.flags(engine, True)
                    output = parse_run(t, invoke(args), True)
                    if engine == 'search':
                        self.assertEqual(output, invoke(args + ['--fresh']))
                    groups[t.a] = [output]
                    no_sym = '--raw' if engine == 'rows' else '--no-symmetry'
                    for row in parse_run(t, invoke(args + [no_sym]), True)[:-1]:
                        uncut.append(tuple(sorted(tuple(h) for h in row['supports'])))
                self.assertEqual(len(uncut), len(set(uncut)))
                self.assertEqual(set(uncut), raw)
                _, actual = assemble(n, engine, True, groups)
                self.assertEqual(actual, reference)

    def test_prefix_accounting(self):
        for e in ENGINES:
            t = Task(3, 3, 6)
            full = run(t, e, True, None)
            for depth in range(4):
                splits = [run(Task(t.n, t.d, t.a, i, 5, depth), e, True, None)
                          for i in range(5)]
                totals = [r[-1] for r in splits]
                self.assertEqual(combine(totals), combine([full[-1]]))
                self.assertCountEqual([r['supports'] for run_ in splits for r in run_[:-1]],
                                      [r['supports'] for r in full[:-1]])
                with self.assertRaises(ValueError):
                    combine(totals[:-1])
                with self.assertRaises(ValueError):
                    combine(totals + totals[:1])

    def test_benchmark_lower(self):
        for n in (1, 2, 3, 4, 5):
            for e in ENGINES:
                groups = defaultdict(list)
                for t in plan(n, e, False, 1, 0):
                    groups[t.a].append(run(t, e, False, None))
                summary, empty = assemble(n, e, False, groups)
                self.assertFalse(empty)
                self.assertEqual(summary['status'], 'unsat')

    def test_incomplete_or_misrouted_output(self):
        for e in ENGINES:
            t = Task(3, 3, 6)
            partial = invoke(t.flags(e, False) + ['--limit', '1'])
            self.assertEqual(partial[-1]['status'], 'limit')
            with self.assertRaises(ValueError):
                parse_run(t, partial, False)
            with self.assertRaises(ValueError):
                parse_run(t, [], False)
            cover = invoke(t.flags(e, False))
            self.assertEqual(cover[-1]['status'], 'sat')
            with self.assertRaises(ValueError):
                parse_run(t, cover, False)
            complete = run(t, e, True, None)
            with self.assertRaises(ValueError):
                parse_run(t, complete[:-1], True)
            with self.assertRaises(ValueError):
                parse_run(Task(3, 3, 7), complete, True)

    def test_independent_vertex_check_rejects_errors(self):
        obj = json.loads((ROOT/'witnesses'/'n13-a.json').read_text())
        for change in ('missing', 'duplicate', 'shrink', 'defect', 'whole', 'float'):
            bad = deepcopy(obj)
            if change == 'missing':
                bad['supports'].pop()
            if change == 'duplicate':
                bad['supports'].append(bad['supports'][0])
            if change == 'shrink':
                bad['supports'][0][0] -= 1
            if change == 'defect':
                bad['defect'] -= 1
            if change == 'whole':
                bad.update(supports=[[13]*6], defect=0)
            if change == 'float':
                bad['supports'][0][0] = 4.0
            with self.assertRaises(ValueError, msg=change):
                verify(bad)


if __name__ == '__main__':
    unittest.main(verbosity=2)
