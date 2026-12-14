#!/usr/bin/env python3
"""Recompute the small table by a deterministic search over signed columns."""
import argparse
import csv
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from math import lcm

from construct import ROOT, column, seed

BASE = seed()


@lru_cache(maxsize=None)
def heights(t):
    return tuple(h for x,y,w,h in column(t, abs(t), F(0), BASE))


def options(k):
    yield [k]
    for a in range(24, k//2+1):
        for x,y in ((1,1),(-1,1),(1,-1),(-1,-1)):
            yield [x*a, y*(k-a)]


def best_triple(k):
    # Prefer a small common lattice side among these one- and two-column choices.
    plans = []
    for row in options(k):
        dims = {tuple(sorted((h, 1/(k*h)))) for t in row for h in heights(t)}
        if len(dims) == k:
            side = lcm(*(z.denominator for pair in dims for z in pair))
            plans.append((side, row, dims))
    plans.sort(key=lambda x: x[0])
    answer = None
    for i, (si, ri, xi) in enumerate(plans):
        if answer and si >= answer[0]:
            break
        for j in range(i):
            sj, rj, xj = plans[j]
            v = lcm(si, sj)
            if (answer and v >= answer[0]) or not xi.isdisjoint(xj):
                continue
            for sk, rk, xk in plans[:j]:
                size = lcm(v, sk)
                if answer and size >= answer[0]:
                    continue
                if xi.isdisjoint(xk) and xj.isdisjoint(xk):
                    answer = size, [rk, rj, ri]
    return answer


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=str, default=str(ROOT/'data'/'recipes.csv'))
    args = ap.parse_args()
    with open(args.out, 'w', newline='', encoding='ascii') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['k', 'A', 'B', 'C'])
        for k in range(51, 117):
            result = best_triple(k)
            if result is None:
                raise ValueError(f'no triple for {k}')
            writer.writerow([k, *(' '.join(map(str, row)) for row in result[1])])
    print('Wrote 66 triples.')


if __name__ == '__main__':
    main()
