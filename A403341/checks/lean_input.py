#!/usr/bin/env python3
"""Emit checks/Upper.lean from the two labeled hexagons. No Lean install needed to generate."""
import argparse
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--check', action='store_true')
args = ap.parse_args()
out = root/'checks'/'Upper.lean'
cert, second = [json.loads((root/'witnesses'/f'n13-{i}.json').read_text()) for i in 'ab']
n = cert['n']
if n != second['n'] or cert['defect'] != second['defect']:
    raise ValueError('incompatible board data')

def convert(h):
    R,S,T,L,U,B=h
    return [n-L,n+R,n-B,n+T,2*n-U,2*n+S]
tiles=[convert(h) for h in cert['supports']]
data=",\n   ".join("⟨"+", ".join(map(str,t))+"⟩" for t in tiles)
others = [convert(h) for h in second['supports']]
otherdata=",\n   ".join("⟨"+", ".join(map(str,t))+"⟩" for t in others)
content = '''import Std

/-!
Kernel-checked finite upper certificate. Coordinates are translated by (n,n).
A row consists of unit faces indexed 2*x (up) and 2*x+1 (down).
Every unit face is tested for containment by checking its coordinate extrema.
No external libraries, native_decide, admissions, or postulates are used.
The geometric interpretation and the separate lower proof are in the paper.
-/
namespace Hexagon

set_option maxRecDepth 16384
set_option maxHeartbeats 16000000

structure Piece where
  x₀ : Nat
  x₁ : Nat
  y₀ : Nat
  y₁ : Nat
  s₀ : Nat
  s₁ : Nat
  deriving Repr

def n : Nat := '''+str(n)+'''
def board : Piece := ⟨0, 2*n, 0, 2*n, n, 3*n⟩
def tilesA : List Piece :=
  ['''+data+''']

def tilesB : List Piece :=
  ['''+otherdata+''']

def Piece.w (p : Piece) := p.x₁ - p.x₀
def Piece.h (p : Piece) := p.y₁ - p.y₀
def Piece.lo (p : Piece) := p.s₀ - (p.x₀ + p.y₀)
def Piece.hi (p : Piece) := p.x₁ + p.y₁ - p.s₁

def Piece.legal (p : Piece) : Bool :=
  (p.x₀ < p.x₁) && (p.x₁ ≤ 2*n) && (p.y₀ < p.y₁) && (p.y₁ ≤ 2*n) &&
  (n ≤ p.s₀) && (p.s₀ < p.s₁) && (p.s₁ ≤ 3*n) &&
  (p.x₀ + p.y₀ ≤ p.s₀) && (p.s₁ ≤ p.x₁ + p.y₁) &&
  (p.lo ≤ min p.w p.h) && (p.hi ≤ min p.w p.h)

def Piece.contains (p : Piece) (y b : Nat) : Bool :=
  let x := b / 2
  let t := b % 2
  (p.x₀ ≤ x) && (x+1 ≤ p.x₁) && (p.y₀ ≤ y) && (y+1 ≤ p.y₁) &&
    (p.s₀ ≤ x+y+t) && (x+y+t+1 ≤ p.s₁)

def Piece.count (p : Piece) : Nat :=
  ((List.range (2*n)).map (fun y =>
    (List.range (4*n)).countP (fun b => p.contains y b))).sum

def Piece.area (p : Piece) := 2*p.w*p.h - p.lo*p.lo - p.hi*p.hi

def Piece.sides (p : Piece) :=
  [p.w-p.lo, p.h-p.hi, p.hi, p.w-p.hi, p.h-p.lo, p.lo]

def different (p q : Piece) : Bool :=
  (List.range 6).all (fun i =>
    let r := q.sides.drop i ++ q.sides.take i
    p.sides != r && p.sides != r.reverse)

def allDifferent : List Piece → Bool
  | [] => true
  | a :: rest => rest.all (different a) && allDifferent rest

def exact (tiles : List Piece) (y b : Nat) : Bool :=
  (tiles.countP (fun t => t.contains y b)) == (board.contains y b).toNat

def defect (ps : List Piece) : Nat :=
  let sizes := ps.map Piece.area
  sizes.foldl max 0 - sizes.foldl min (6*n*n)

theorem nontrivialA : tilesA.length = '''+str(len(tiles))+''' ∧ 2 ≤ tilesA.length := by decide +kernel

theorem shapesA : tilesA.all Piece.legal = true ∧ allDifferent tilesA = true := by
  decide +kernel

theorem coverageA :
    (List.range (2*n)).all (fun y => (List.range (4*n)).all (exact tilesA y)) = true := by
  decide +kernel

theorem countsA : tilesA.all (fun p => 0 < p.count && p.count == p.area) = true ∧
    (tilesA.map Piece.count).sum = 6*n*n := by
  decide +kernel

theorem spreadA : defect tilesA = '''+str(cert["defect"])+''' := by decide +kernel

#print axioms nontrivialA
#print axioms shapesA
#print axioms coverageA
#print axioms countsA
#print axioms spreadA

theorem nontrivialB : tilesB.length = '''+str(len(others))+''' ∧ 2 ≤ tilesB.length := by decide +kernel

theorem shapesB : tilesB.all Piece.legal = true ∧ allDifferent tilesB = true := by
  decide +kernel

theorem coverageB :
    (List.range (2*n)).all (fun y => (List.range (4*n)).all (exact tilesB y)) = true := by
  decide +kernel

theorem countsB : tilesB.all (fun p => 0 < p.count && p.count == p.area) = true ∧
    (tilesB.map Piece.count).sum = 6*n*n := by
  decide +kernel

theorem spreadB : defect tilesB = '''+str(cert["defect"])+''' := by decide +kernel

#print axioms nontrivialB
#print axioms shapesB
#print axioms coverageB
#print axioms countsB
#print axioms spreadB

end Hexagon
'''

if args.check:
    if out.read_text(encoding='utf-8') != content:
        raise ValueError('Upper.lean differs from the JSON witnesses')
    print('Lean inputs agree with both JSON witnesses.')
else:
    out.write_text(content, encoding='utf-8')
