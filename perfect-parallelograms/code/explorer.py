#!/usr/bin/env python3
"""Build the standalone viewer without fetching external assets."""
import argparse
import csv
import json
from pathlib import Path

from construct import recipe, ROOT


def payload():
    with (ROOT/'data'/'seed24.csv').open(encoding='ascii') as f:
        rows = [[int(v) for v in r[1:]] for r in list(csv.reader(f))[1:]]
    return dict(seed=rows, small=[recipe(k) for k in range(51,117)])


def render():
    source = ROOT/'code'
    html = (source/'explorer.template.html').read_text(encoding='utf-8')
    library = (source/'integer.js').read_text(encoding='utf-8').rstrip()
    data = json.dumps(payload(), separators=(',', ':'))
    notice = (ROOT/'data'/'SEED-LICENSE.txt').read_text(encoding='ascii').strip()
    for key, value in [('/*LIBRARY*/',library), ('/*DATA*/',data), ('SEED_LICENSE',notice)]:
        if html.count(key) != 1:
            raise ValueError('missing or duplicate placeholder '+key)
        html = html.replace(key, value)
    return html


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check', action='store_true', help='compare HTML with the current sources')
    args = ap.parse_args()
    content = render()
    path = ROOT/'explorer.html'
    if args.check:
        if path.read_text(encoding='utf-8') != content:
            raise ValueError('stale demonstration, run make explorer')
        print('Explorer agrees with the seed, source and plans.')
    else:
        path.write_text(content,encoding='utf-8')
