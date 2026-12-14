#!/usr/bin/env python3
"""Finite part of the classification of intersections W_s ∩ W_t.

Integer residues are used only to prove inequality. All five coincidences
are checked over Q using the core widths of the two seed boards.
"""
from fractions import Fraction as F
from math import lcm

from check import check_board, need, seed

N = 4435200
MOD = 2**61 - 1
EXCEPTIONS = {31: (2400,2475), 34: (1540,1584), 43: (2816,2880),
              174: (1575,1584), 383: (2304,2310)}


def order(x):
    def v(n):
        return (n & -n).bit_length()-1
    return v(x.numerator)-v(x.denominator)


def core_rows(tiles):
    return {24: [F(w,N) for _,_,w,_ in tiles],
            25: [F(1,25)]+[F(24*h,25*N) for _,_,_,h in tiles]}


def check_cores(cores):
    for label, row in cores.items():
        values = sorted(row)
        den = lcm(*(x.denominator for x in values))
        sign = 1 if label == 25 else -1
        observed = (den, values[0], values[-1], min(sign*order(x) for x in values),
                    max(sign*order(x) for x in values))
        expected = ((16128, F(1,21), F(55,63), 0, 8) if label == 24 else
                    (6875, F(1,25), F(21,25), 0, 8))
        need(len(set(row)) == label and observed == expected, 'bad core')
        need(max(a/b for a,b in zip(values,values[1:])) == F(384,385), 'core gap')
        print(f'{den} W_{label}:', *(int(x*den) for x in values))
        for s,(a,b) in EXCEPTIONS.items():
            if s % 2 == label % 2:
                need(F(a,den) in row and F(b,den) in row and F(a,b) == F(s+1,s+2),
                     f'bad witness for {s}')


def residue(x):
    return x.numerator*pow(x.denominator,-1,MOD) % MOD


def finite_part(label, core):
    # Separate parities cannot intersect by the argument in Section 4. Keep
    # one dictionary at a time so that the check fits in a few hundred MB.
    seen = {}
    values = list(map(residue, core))
    hits = []
    count = 0
    for t in range(label,3100,2):
        if t > label:
            z = pow(t,-1,MOD)
            r = (t-1)*z % MOD
            values = [z,r] + [r*x % MOD for x in values]
        need(len(values) == t, 'wrong number of widths')
        for x in values:
            if x in seen:
                hits.append((seen[x],t))
            seen[x] = t
        count += t
    need(count == len(seen)+len(hits), 'bad width total')
    return hits, count


def main():
    tiles = seed()
    check_board(tiles, N, 24, set())
    cores = core_rows(tiles)
    check_cores(cores)
    need(F(96,275) in cores[25] and F(96,275) in [F(h,N) for _,_,_,h in tiles],
         'signed conflict missing')
    a, x = finite_part(24, cores[24])
    b, y = finite_part(25, cores[25])
    pairs = sorted(a+b)
    need(pairs == [(s,s+2) for s in sorted(EXCEPTIONS)], 'unexplained collision')
    need(x+y == sum(range(24,3100)) == 4803174, 'wrong scan range')
    print(f'{x+y:,} widths for labels 24 to 3099. All intersections:', pairs)


if __name__ == '__main__':
    main()
