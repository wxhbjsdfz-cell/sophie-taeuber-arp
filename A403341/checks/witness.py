#!/usr/bin/env python3
"""Independent, integer-only verification by expanding a witness into unit faces."""
import argparse
import json
from pathlib import Path


def check(condition, message):
    if not condition:
        raise ValueError(message)


def forms(z):
    x, y = z
    return x, x + y, y, -x, -x - y, -y


def vertices(n):
    return {(x, y) for x in range(-n, n + 1) for y in range(-n, n + 1)
            if abs(x + y) <= n}


def unit_faces(points):
    triangles = set()
    for x, y in points:
        for s in (1, -1):
            u, v = (x + s, y), (x, y + s)
            if u in points and v in points:
                triangles.add(tuple(sorted(((x, y), u, v))))
    return triangles


def hull(points):
    """Counterclockwise convex hull by the monotone chain algorithm."""
    def half(ordered):
        stack = []
        for x, y in ordered:
            while len(stack) > 1:
                (ax, ay), (bx, by) = stack[-2:]
                if (bx - ax) * (y - ay) > (by - ay) * (x - ax):
                    break
                stack.pop()
            stack.append((x, y))
        return stack[:-1]
    p = sorted(points)
    return half(p) + half(reversed(p))


def twice_area(polygon):
    return sum(x * v - y * u for (x, y), (u, v)
               in zip(polygon, polygon[1:] + polygon[:1]))


def congruence_key(points):
    """Normalize vertex sets under translations and all 12 lattice symmetries."""
    def images():
        p = points
        for _ in range(6):
            for q in (p, [(y, x) for x, y in p]):
                u, v = min(q)
                yield tuple(sorted((x - u, y - v) for x, y in q))
            p = [(-y, x + y) for x, y in p]
    return min(images())


def verify(data):
    n = data['n']
    check(type(n) is int and n > 0, 'bad board side')
    board = vertices(n)
    remaining = unit_faces(board)
    check(len(remaining) == 6 * n * n, 'incorrect board construction')
    check(len(data['supports']) >= 2, 'fewer than two pieces')
    seen, pieces = set(), []
    for i, h in enumerate(data['supports'], start=1):
        check(len(h) == 6 and all(type(u) is int and -n <= u <= n for u in h),
              f'piece {i} has invalid supports')
        points = {p for p in board if all(x <= y for x, y in zip(forms(p), h))}
        faces = unit_faces(points)
        check(faces, f'piece {i} empty')
        actual = {p for t in faces for p in t}
        check(actual == points, f'piece {i} has isolated vertices')
        tight = list(map(max, zip(*(forms(p) for p in actual))))
        check(tight == list(h), f'piece {i} has redundant bounds')
        polygon = hull(actual)
        check(twice_area(polygon) == len(faces), f'piece {i} is not convex')
        check(faces <= remaining, f'overlap involving piece {i}')
        remaining -= faces
        key = congruence_key(polygon)
        check(key not in seen, f'piece {i} repeats a shape up to isometry')
        seen.add(key)
        pieces.append((len(faces), polygon))
    check(not remaining, f'{len(remaining)} uncovered triangles')
    areas = [a for a, _ in pieces]
    check(max(areas) - min(areas) == data['defect'], 'wrong defect')
    return pieces


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('files', nargs='+', type=Path)
    args = ap.parse_args()
    for file in args.files:
        data = json.loads(file.read_text(encoding='utf-8'))
        areas = [a for a, _ in verify(data)]
        print(f"{file}: OK, n={data['n']}, {len(areas)} pieces, "
              f"{sum(areas)} faces, defect={data['defect']}, areas={sorted(areas)}")


if __name__ == '__main__':
    main()
