#!/usr/bin/env python3
"""Exact formulas, support determinants, area windows and independent counts."""
import argparse
import json
from collections import Counter
from itertools import combinations


def check(ok, message):
    if not ok:
        raise ArithmeticError(message)


def classes(n):
    """Congruence classes fitting H_n, excluding the whole board."""
    num = (5*n**4 + 34*n**3 + 80*n**2 + 16*n - 32
           - (n % 2)*(2*n + 5))
    q, r = divmod(num, 32)
    check(r == 0, 'nonintegral class formula')
    return q


def placements(n):
    """Placed polygons of positive area properly contained in H_n."""
    num = (266*n**6 + 1596*n**5 + 4145*n**4 + 2580*n**3
           + 644*n**2 - 96*n - 480 - 15*(n % 2))
    q, r = divmod(num, 480)
    check(r == 0, 'nonintegral placement formula')
    return q


def histogram(n):
    """Count by area without hashing either polygons or side tuples."""
    counts = Counter()
    for w in range(1, 2*n+1):
        for h in range(w, 2*n+1):
            for p in range(w//2 + 1):
                for q in range(p, w-p+1):
                    t = w+h-p-q
                    area = 2*w*h-p*p-q*q
                    if t <= 2*n and t+q <= 3*n and 0 < area < 6*n*n:
                        counts[area] += 1
    check(sum(counts.values()) == classes(n), f'class formula at {n}')
    return counts


def triangle(k):
    return (k+1)*(k+2)//2 if k >= 0 else 0


def below(a, b, k):
    """Pairs in the integer rectangle [0,a] x [0,b] with sum at most k."""
    return (triangle(k) - triangle(k-a-1) - triangle(k-b-1)
            + triangle(k-a-b-2))


def by_translation(n):
    """Finite four-loop sum for the interpolation values in the paper."""
    total = 0
    for w in range(1, 2*n+1):
        for h in range(1, 2*n+1):
            a, b = 2*n-w, 2*n-h
            allowed = (a+1)*(b+1)
            caps = [below(a, b, n-i-1) for i in range(min(w, h)+1)]
            for p, low in enumerate(caps):
                for q, high in enumerate(caps):
                    if 1 <= w+h-p-q <= 2*n:
                        total += allowed - low - high
    return total-1  # delete the board itself


def det(rows):
    """Laplace expansion on a sparsest row, with integer arithmetic."""
    if not rows:
        return 1
    i = min(range(len(rows)), key=lambda j: sum(x != 0 for x in rows[j]))
    rest = rows[:i] + rows[i+1:]
    return sum((-1)**(i+j) * value * det([r[:j]+r[j+1:] for r in rest])
               for j, value in enumerate(rows[i]) if value)


def minors():
    identity = [[int(i == j) for j in range(6)] for i in range(6)]
    angles = [[row[j]-row[(j-1) % 6]-row[(j+1) % 6] for j in range(6)]
              for row in identity]
    counts = Counter(abs(det(list(x))) for x in combinations(identity+angles, 6))
    check(counts == {0: 430, 1: 492, 2: 2}, f'minor histogram {counts}')
    return counts


def windows(n, d, counts):
    """Expand a product of (1+z^b)^c_b using integer bit sets."""
    area = 6*n*n
    possible = []
    exact_min = []
    for a in range(1, area//2+1):
        cap = min(d, area-1-a)
        if (area+a+cap-1)//(a+cap) > area//a:
            continue
        bits = 1
        for b in range(a, a+cap+1):
            for _ in range(counts[b] - int(a == b)):
                bits |= bits << b
        with_min = bits << a if counts[a] else 0
        if (bits | with_min) >> area & 1:
            possible.append(a)
        if with_min >> area & 1:
            exact_min.append(a)
    return possible, exact_min


def multiplicities(n, a, d, counts):
    """All terminal count vectors using area a at least once."""
    def step(j, total, prefix):
        if j == d+1:
            if total == 0:
                yield prefix
            return
        b = a+j
        for k in range(int(j == 0), 1+min(counts[b], total//b)):
            yield from step(j+1, total-b*k, prefix+[k])
    return list(step(0, 6*n*n, []))


def record(n, d):
    counts = histogram(n)
    live, exact = windows(n, d, counts)
    return dict(n=n, d=d, classes=classes(n), placements=placements(n),
                windows=live, exact_minimum=exact)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--through', type=int, default=15)
    ap.add_argument('--window', type=int, nargs=2, metavar=('N', 'D'))
    args = ap.parse_args()
    if args.window:
        n, d = args.window
        check(n > 0 and d >= 0, 'invalid n,d')
        print(json.dumps(record(n, d), sort_keys=True))
        return
    check(args.through >= 14, 'need seven evaluations per parity')
    print('Absolute determinants:', dict(sorted(minors().items())))
    print('n  classes  placements')
    for n in range(1, args.through+1):
        census = histogram(n)
        count = by_translation(n)
        check(count == placements(n), f'placement formula at {n}')
        print(f'{n:2} {sum(census.values()):7} {count:11}')
    c = histogram(13)
    for d in (3, 4):
        live, exact = windows(13, d, c)
        check(set(exact) == {a for a in live if multiplicities(13, a, d, c)},
              'inconsistent sums')
        print(f'n=13 d={d}: {len(live)} windows, {len(exact)} exact minima')
    vectors = multiplicities(13, 44, 4, c)
    check(len(vectors) == 42 and {sum(v) for v in vectors} == {22}, '44..48')
    print('44..48: 42 possible multiplicity vectors, each with 22 pieces')


if __name__ == '__main__':
    main()
