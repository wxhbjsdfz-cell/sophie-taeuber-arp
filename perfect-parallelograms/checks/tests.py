#!/usr/bin/env python3
"""Replay the short printed recipe and run independent geometry and rejection tests."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

from check import need, verify
from families import verify_family
from check import seed

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'code'))
from construct import build, recipe  # noqa: E402
from family import pack  # noqa: E402


def read(name):
    return json.loads((ROOT/'data'/name).read_text(encoding='ascii'))


def small(k):
    if k in {54,63,112}:
        a,b = 25,26
    elif k in {55,56,64,66,70,72,75,80,84,88,90,96,100,105}:
        a,b = 24,26
    elif k == 60:
        a,b = 24,27
    else:
        a,b = 24,25
    return [[k],[a,k-a],[b,k-b]]


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise ValueError('invalid input was accepted')


def main():
    digest = sha256((ROOT/'data'/'seed24.csv').read_bytes()).hexdigest()
    need(digest == '8a258cfc2bcc0c3e69dd5536c17932b7617fa350895151f9bfcd5b88bacd9184',
         'unexpected source data')
    for k in (51,53):
        obj = read(f'hex-k{k}.json')
        need(obj == build(k), 'explicit example differs')
        need(verify(obj) == 3*k, 'projection')
        bits = sum(abs(t)-24 for row in obj['columns'] for t in row)
        for mask in (1, (1 << (bits-1)), (1 << bits)-1):
            flipped = build(k, flips=mask)
            need(verify(flipped) == 3*k and flipped['squares'] != obj['squares'], 'flips')
            need(flipped['side'] == obj['side'], 'flip changed the grid')
        reject(build, k, None, 1 << bits)
    print('Seed checksum, full projections and strip flips passed.')
    for k in range(51,117):
        for panels in (small(k), recipe(k)):
            need(verify(build(k,panels),project=False) == 3*k, 'small case')
    for k in (117,118,409,412,414,449,451,779,781,1521,1523,1599,1600,1601):
        need(verify(build(k),project=False) == 3*k, 'transition case')
    print('Exact integer geometry for both sets of 66 small triples and 14 further cases passed.')
    for k in (1000,1001,1009):
        need(pack(k) == read(f'family-k{k}.json'), 'family differs')
    for k in (53,91,128):
        compact = pack(k)
        need(compact['columns'] == pack(k, exact=True)['columns'], 'arithmetic disagreement')
        need(verify_family(compact,seed()) == k*len(compact['columns']), 'bad family')
    print('Compact plans reproduced. Exact and modular samples agree.')
    reject(recipe,50)
    reject(build,51,[[25,24]])
    reject(build,51,[[23,28]])
    reject(pack,51,26)
    reject(build,51,None,-1)
    bad = deepcopy(obj)
    bad['squares'][2] = bad['squares'][0]
    reject(verify,bad)
    bad = deepcopy(obj)
    bad['squares'][1][0][0] += obj['side']
    reject(verify,bad)
    bad = deepcopy(obj)
    bad['triangle_area'] += 1
    reject(verify,bad)
    bad = deepcopy(obj)
    bad['squares'][0][1][:2] = bad['squares'][0][0][:2]
    reject(verify,bad)
    bad = deepcopy(compact)
    bad['columns'].append(bad['columns'][0])
    reject(verify_family,bad,seed())
    print('Malformed inputs and repeated shapes rejected.')


if __name__ == '__main__':
    main()
