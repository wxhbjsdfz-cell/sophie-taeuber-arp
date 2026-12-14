#!/usr/bin/env python3
"""Compare snapshots at the same root residues with the release program and the logs."""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def run(binary, a, part, parts):
    command = [str(ROOT/'build'/binary), '13', '4', '--a', str(a), '--part', str(part), str(parts)]
    return json.loads(subprocess.check_output(command, text=True))


def compare(log, a, binary, versions, indices):
    records = {r['part']: r for r in map(json.loads, (ROOT/'results'/log).read_text().splitlines())
               if r['a'] == a and r['d'] == 4 and r['parts'] > 1}
    for i in indices:
        baseline = records[i]
        for program in [binary] + versions:
            row = run(program, a, i, baseline['parts'])
            if row != baseline:
                raise ValueError(f'check failed for {program}, {a}, {i}')
        print(f'a={a}, residue {i}, {baseline["nodes"]:,} nodes: matched all versions')


if __name__ == '__main__':
    compare('parts-search.jsonl', 44, 'search', ['support-early','support-cache'],
            [30, 34, 37, 42, 163, 166])
    compare('cross-rows.jsonl', 47, 'rows', ['rows-early'], [2, 34, 45, 46, 52, 54, 57])
