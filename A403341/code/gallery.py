#!/usr/bin/env python3
"""Generate a portable gallery from the exact representatives. No network resources."""
import argparse
import json
from pathlib import Path

from reproduce import ROOT, canonical, need


def read(path):
    return json.loads((ROOT/path).read_text(encoding='utf-8'))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    reps = read('results/representatives.json')
    marked = [read(f'witnesses/n13-{s}.json')['supports'] for s in 'ab']
    need(set(map(canonical, marked)) == set(map(canonical, reps['13'])), 'n=13 examples')
    # Only the side-13 records are reoriented and relabeled to match the printed table.
    reps['13'] = marked
    source = Path(__file__).with_name('gallery.template.html').read_text(encoding='utf-8')
    need(source.count('/*DATA*/') == 1, 'data location')
    html = source.replace('/*DATA*/', json.dumps(reps, separators=(',', ':')))
    output = ROOT/'gallery.html'
    if args.check:
        need(output.read_text(encoding='utf-8') == html, 'regenerate with make gallery')
        print('Gallery agrees with the JSON representatives.')
    else:
        output.write_text(html, encoding='utf-8')


if __name__ == '__main__':
    main()
