#!/usr/bin/env python3
"""Compare the numerical tables printed in both manuscripts with checked data."""
from math import lcm
from pathlib import Path
import re

from check import need, seed
from intersections import EXCEPTIONS, core_rows
from tests import read, small

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT/'paper'/'shared.tex').read_text(encoding='utf-8')


def section(name):
    marker = '\\newcommand{\\' + name + '}'
    return SOURCE.split(marker, 1)[1].split(r'\newcommand{', 1)[0]


def numbers(line):
    return [int(s) for s in re.findall(r'[0-9]+',line)]


def rows(name):
    table = section(name).split(r'\midrule',1)[1].split(r'\bottomrule',1)[0]
    return [numbers(line.replace(r'\,','')) for line in table.splitlines() if '&' in line]


def check_tables():
    table = rows('seedtable')
    need([row[:4] for row in table]+[row[4:] for row in table] == seed(), 'printed seed')
    printed = section('corerows').replace(r'\,','').replace('_','')
    parts = printed.split('W')
    for i, (c, row) in enumerate(core_rows(seed()).items()):
        denominator = lcm(*(x.denominator for x in row))
        need(numbers(parts[i])[-1] == denominator, 'printed denominator')
        values = numbers(parts[i+1].split(r'\}',1)[0])
        need(values == [c]+sorted(int(denominator*x) for x in row), 'printed core')
    exc = [numbers(x) for x in section('exceptions').splitlines() if '&' in x]
    need(list(zip(*exc)) == [(s,*ab) for s,ab in EXCEPTIONS.items()], 'exception table')
    for k,q,m,h in rows('groupcounts'):
        obj = read(f'family-k{k}.json')
        need(len(obj['columns']) == q and k*q == m and q//3 == h, 'family counts')
    plans = [numbers(x) for x in section('smallplans').splitlines() if '&' in x]
    need(len(plans) == 4, 'plan row count')
    for k in range(51,117):
        a,b = next(row[:2] for row in plans if len(row)==2 or k in row[2:])
        need(small(k) == [[k],[a,k-a],[b,k-b]], 'printed plan')
    print('Printed seed, core widths, exceptions, small plans and family counts agree.')


if __name__ == '__main__':
    check_tables()
