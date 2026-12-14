#!/usr/bin/env python3
"""Pack equal-area square layouts with no shared shapes between any two layouts.

Candidates are complementary pairs t, k-t and the single column k. A residue may cause
unnecessary discards, never a false certificate. --exact uses rationals instead.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import json
from pathlib import Path

from construct import require, seed

MOD = 2**61-1


def width_rows(limit, exact):
    """Yields W_t as pairs (z, 1/z), using the strip recurrence."""
    def rep(q):
        if exact:
            return q
        return q.numerator*pow(q.denominator, -1, MOD) % MOD

    def mul(a, b):
        return a*b if exact else (a*b) % MOD

    base = seed()
    widths = [(rep(w), rep(1/w)) for _, _, w, h in base]
    heights = [(rep(h), rep(1/h)) for _, _, w, h in base]
    yield 24, widths
    for t in range(25, limit+1):
        z, r = rep(Fraction(1,t)), rep(Fraction(t-1,t))
        inv_r = rep(Fraction(t,t-1))
        widths, heights = ([(z, t)]+[(mul(r,h), mul(inv_r,b)) for h,b in heights],
                           [(1,1)]+widths)
        yield t, widths


def pack(k, minimum=24, exact=False, single=True):
    require(k >= 51 and 24 <= minimum and 2*minimum < k, 'use 24 <= minimum < k/2')
    seen = set()
    rejected = []
    inv_k = Fraction(1,k) if exact else pow(k,-1,MOD)
    for t, row in width_rows(k if single else k-minimum, exact):
        if t != k and (t < minimum or 2*t == k or t > k-minimum):
            continue
        candidate = k if t == k else min(t,k-t)
        for h, z in row:
            if h in seen:
                rejected.append(candidate)
                break
            seen.add(h)
            seen.add(z*inv_k if exact else (z*inv_k) % MOD)
        # Earlier residues are deliberately retained even if that board is
        # discarded. This can only reduce the reported number of boards.
    skip = set(rejected)
    columns = [[i,k-i] for i in range(minimum,(k+1)//2) if i not in skip]
    if single and k not in skip:
        columns.append([k])
    return dict(k=k, minimum=minimum, arithmetic='rational' if exact else str(MOD),
                columns=columns)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('k', type=int)
    ap.add_argument('--minimum', type=int, default=24)
    ap.add_argument('--pairs-only', action='store_true', help='omit the one-column square')
    ap.add_argument('--exact', action='store_true', help='use fractions, suitable for smaller k')
    ap.add_argument('--out', type=Path)
    a = ap.parse_args()
    data = pack(a.k, a.minimum, a.exact, not a.pairs_only)
    count = len(data['columns'])
    print(f'{count} square layouts, {a.k*count:,} different shapes.')
    if a.out:
        a.out.parent.mkdir(exist_ok=True, parents=True)
        a.out.write_text(json.dumps(data, separators=(',', ':'))+'\n', encoding='ascii')
