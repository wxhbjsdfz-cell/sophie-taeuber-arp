#!/usr/bin/env python3
"""Create a small Lean kernel input for the starting board and two explicit triples."""
import argparse
import json
from pathlib import Path
from check import seed

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT/'checks'/'Examples.lean'

HEADER = '''import Std

/-!
Finite integer checks. The geometric implication from a tiling of three
squares to a tiling of the hexagon is proved in the paper. The 24-rectangle
input is from platers/mondrian-problem (see data/SEED-LICENSE.txt).
-/
namespace TripleSquares

set_option maxRecDepth 65536
set_option maxHeartbeats 80000000

structure Rect where
  x : Nat
  y : Nat
  w : Nat
  h : Nat

def inside (n k : Nat) (r : Rect) : Bool :=
  0 < r.w && 0 < r.h && r.x+r.w ≤ n && r.y+r.h ≤ n && r.w*r.h*k == n*n

def separate (p q : Rect) : Bool :=
  p.x+p.w ≤ q.x || q.x+q.w ≤ p.x || p.y+p.h ≤ q.y || q.y+q.h ≤ p.y

def distinct (p q : Rect) : Bool :=
  !(p.w == q.w && p.h == q.h) && !(p.w == q.h && p.h == q.w)

def everyPair (f : Rect → Rect → Bool) : List Rect → Bool
  | [] => true
  | p :: rest => rest.all (f p) && everyPair f rest

def board (n k : Nat) (rs : List Rect) : Bool :=
  rs.length == k && rs.all (inside n k) && everyPair separate rs &&
  (rs.map (fun p => p.w*p.h)).sum == n*n

'''


def definition(name, rows):
    content = ',\n   '.join('⟨'+', '.join(map(str, r))+'⟩' for r in rows)
    return f'def {name} : List Rect :=\n  ['+content+']\n\n'


def theorem(name, prop):
    return (f'theorem {name} : {prop} = true := by decide +kernel\n'
            f'#print axioms {name}\n\n')


def render():
    result = HEADER+definition('base', seed())
    result += theorem('baseChecked', '(board 4435200 24 base && everyPair distinct base)')
    for k in (51, 53):
        obj = json.loads((ROOT/'data'/f'hex-k{k}.json').read_text())
        if obj['k'] != k or len(obj['squares']) != 3:
            raise ValueError('bad board count')
        names = [f'k{k}{tag}' for tag in 'ABC']
        result += f"def n{k} : Nat := {obj['side']}\n\n"
        for name, rows in zip(names, obj['squares']):
            result += definition(name, rows)
            result += theorem(name+'Checked', f'board n{k} {k} {name}')
        result += theorem(f'noRepeats{k}', 'everyPair distinct ('+' ++ '.join(names)+')')
    return result+'end TripleSquares\n'


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    source = render()
    if args.check:
        if PATH.read_text(encoding='utf-8') != source:
            raise ValueError('Lean data and original certificates differ')
        print('Lean input agrees with the three certificates.')
    else:
        PATH.write_text(source, encoding='utf-8')
