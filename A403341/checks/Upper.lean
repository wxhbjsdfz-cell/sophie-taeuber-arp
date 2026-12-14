import Std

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

def n : Nat := 13
def board : Piece := ⟨0, 2*n, 0, 2*n, n, 3*n⟩
def tilesA : List Piece :=
  [⟨3, 17, 0, 10, 13, 17⟩,
   ⟨0, 11, 10, 14, 13, 25⟩,
   ⟨7, 19, 0, 10, 17, 21⟩,
   ⟨19, 21, 0, 20, 19, 39⟩,
   ⟨21, 26, 0, 8, 21, 34⟩,
   ⟨21, 26, 8, 18, 29, 39⟩,
   ⟨11, 19, 2, 14, 21, 26⟩,
   ⟨16, 19, 7, 23, 26, 39⟩,
   ⟨0, 12, 14, 18, 14, 26⟩,
   ⟨0, 8, 18, 26, 18, 27⟩,
   ⟨8, 16, 10, 19, 26, 35⟩,
   ⟨1, 10, 19, 26, 27, 36⟩,
   ⟨10, 16, 19, 26, 29, 39⟩]

def tilesB : List Piece :=
  [⟨3, 17, 0, 10, 13, 17⟩,
   ⟨0, 11, 10, 14, 13, 25⟩,
   ⟨7, 19, 0, 10, 17, 21⟩,
   ⟨19, 21, 0, 20, 19, 39⟩,
   ⟨21, 26, 0, 10, 21, 31⟩,
   ⟨21, 26, 5, 18, 31, 39⟩,
   ⟨11, 19, 2, 14, 21, 26⟩,
   ⟨16, 19, 7, 23, 26, 39⟩,
   ⟨0, 12, 14, 18, 14, 26⟩,
   ⟨0, 8, 18, 26, 18, 27⟩,
   ⟨8, 16, 10, 19, 26, 35⟩,
   ⟨1, 10, 19, 26, 27, 36⟩,
   ⟨10, 16, 19, 26, 29, 39⟩]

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

theorem nontrivialA : tilesA.length = 13 ∧ 2 ≤ tilesA.length := by decide +kernel

theorem shapesA : tilesA.all Piece.legal = true ∧ allDifferent tilesA = true := by
  decide +kernel

theorem coverageA :
    (List.range (2*n)).all (fun y => (List.range (4*n)).all (exact tilesA y)) = true := by
  decide +kernel

theorem countsA : tilesA.all (fun p => 0 < p.count && p.count == p.area) = true ∧
    (tilesA.map Piece.count).sum = 6*n*n := by
  decide +kernel

theorem spreadA : defect tilesA = 5 := by decide +kernel

#print axioms nontrivialA
#print axioms shapesA
#print axioms coverageA
#print axioms countsA
#print axioms spreadA

theorem nontrivialB : tilesB.length = 13 ∧ 2 ≤ tilesB.length := by decide +kernel

theorem shapesB : tilesB.all Piece.legal = true ∧ allDifferent tilesB = true := by
  decide +kernel

theorem coverageB :
    (List.range (2*n)).all (fun y => (List.range (4*n)).all (exact tilesB y)) = true := by
  decide +kernel

theorem countsB : tilesB.all (fun p => 0 < p.count && p.count == p.area) = true ∧
    (tilesB.map Piece.count).sum = 6*n*n := by
  decide +kernel

theorem spreadB : defect tilesB = 5 := by decide +kernel

#print axioms nontrivialB
#print axioms shapesB
#print axioms coverageB
#print axioms countsB
#print axioms spreadB

end Hexagon
