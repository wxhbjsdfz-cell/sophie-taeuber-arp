#!/usr/bin/env python3
"""Check 51 <= k < 1600 using an independent recurrence in a residue ring."""
from __future__ import annotations

from pathlib import Path
import sys

from check import check_board, need, seed

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'code'))
from construct import recipe  # noqa: E402

MOD = 2**61-1  # Only invertibility of the actual denominators is needed.
N = 4435200


def finite(tiles):
    # Store both x and 1/x. Multiplying x by a/b multiplies 1/x by b/a.
    # The ordinary recursion is independent of the outside-in coordinate routine.
    inv = [0]+[pow(i, -1, MOD) for i in range(1, 1601)]
    def base(z):
        x = z*pow(N, -1, MOD) % MOD
        return x, pow(x, -1, MOD)
    widths = [base(w) for _, _, w, h in tiles]
    heights = [base(h) for _, _, w, h in tiles]
    wanted = {}
    cases = {}
    for k in range(51, 1600):
        cols = recipe(k)
        need(len(cols) == 3 and all(sum(map(abs, row)) == k for row in cols),
             f'bad column counts at {k}')
        need(all(abs(t) >= 24 for row in cols for t in row), 'column too small')
        highest = max(abs(t) for row in cols for t in row)
        cases.setdefault(highest, []).append((k, cols))
        for row in cols:
            for t in row:
                wanted[t] = max(wanted.get(t, 0), highest)
    # Keep just those residue lists that will be needed again.
    current = {}
    checked = count = 0
    for t in range(24, max(cases)+1):
        if t > 24:
            scale, back = (t-1)*inv[t] % MOD, t*inv[t-1] % MOD
            widths, heights = ([(inv[t], t)]+[(scale*x % MOD, back*y % MOD)
                                                for x,y in heights],
                               [(1, 1)]+widths)
        if t in wanted:
            current[t] = widths
        if -t in wanted:
            current[-t] = heights
        for k, cols in cases.get(t, ()):
            seen = set()
            for row in cols:
                for c in row:
                    need(len(current[c]) == abs(c), 'column size')
                    for z, inverse in current[c]:
                        # Every rectangle has area 1/k. A shape repeats exactly
                        # when its height equals a previous height or width.
                        if z in seen:
                            raise ValueError(f'possible collision at k={k}, column={c}')
                        seen.add(z)
                        seen.add(inverse*inv[k] % MOD)
                        count += 1
            checked += 1
        current = {c:v for c,v in current.items() if wanted[c] > t}
    need(checked == 1549 and count == 3*sum(range(51, 1600)), 'case accounting')
    print(f'Checked {checked} values of k, {count:,} rectangles, no modular collisions.')


if __name__ == '__main__':
    data = seed()
    check_board(data, N, 24, set())
    finite(data)
