#!/usr/bin/env python3
"""Independent strip traversal for the compact families of equal-area squares.

Accumulate the height scale from the outside of each column, without importing
the planner or the generator. Use a different residue modulus for this test.
"""
import json
from pathlib import Path

from check import check_board, need, seed

ROOT = Path(__file__).resolve().parents[1]
M = 2**89-1
N = 4435200


def verify_family(cert, tiles):
    k, rows = cert['k'], cert['columns']
    need(type(k) is int and k >= 51 and rows, 'bad family')
    inv = [0]+[pow(i,-1,M) for i in range(1,k+1)]
    base = []
    for index in (2,3):
        base.append([(r[index]*pow(N,-1,M) % M, N*pow(r[index],-1,M) % M) for r in tiles])
    seen = set()
    count = 0

    def add(z, back):
        nonlocal count
        need(z*back % M == 1 and z not in seen, 'wrong inverse or shape collision')
        seen.add(z)
        seen.add(back*inv[k] % M)
        count += 1

    for parts in rows:
        need(len(parts) in (1,2) and all(type(t) is int and t >= 24 for t in parts)
             and sum(parts) == k, 'bad pair')
        for t in parts:
            scale = back = 1
            transpose = True
            for j in range(t,24,-1):
                if transpose:
                    add(scale*inv[j] % M, back*j % M)
                    scale = scale*(j-1)*inv[j] % M
                    back = back*j*inv[j-1] % M
                else:
                    add(scale, back)
                transpose = not transpose
            for a,b in base[0 if transpose else 1]:
                add(scale*a % M, back*b % M)
    need(count == k*len(rows), 'wrong number of shapes')
    return count


if __name__ == '__main__':
    data = seed()
    check_board(data,N,24,set())
    for k, q in [(1000,447),(1001,463),(1009,477)]:
        cert = json.loads((ROOT/'data'/f'family-k{k}.json').read_text(encoding='ascii'))
        count = verify_family(cert,data)
        need(cert['k'] == k and count == k*q, 'unexpected family size')
        print(f'k={k}, {q} squares, {count:,} distinct shapes checked.')
