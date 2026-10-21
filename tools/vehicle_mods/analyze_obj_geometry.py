#!/usr/bin/env python3
import math
import pathlib
import sys
from collections import defaultdict


class DSU:
    def __init__(self, n):
        self.p = list(range(n))
        self.r = [0] * n

    def find(self, a):
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        a = self.find(a)
        b = self.find(b)
        if a == b:
            return
        if self.r[a] < self.r[b]:
            a, b = b, a
        self.p[b] = a
        if self.r[a] == self.r[b]:
            self.r[a] += 1


def bbox(points):
    lo = [min(p[i] for p in points) for i in range(3)]
    hi = [max(p[i] for p in points) for i in range(3)]
    center = [(lo[i] + hi[i]) * 0.5 for i in range(3)]
    extent = [hi[i] - lo[i] for i in range(3)]
    return lo, hi, center, extent


def principal_axis(points):
    if len(points) < 2:
        return (0.0, 0.0, 1.0)
    mean = [sum(p[i] for p in points) / len(points) for i in range(3)]
    c = [[0.0] * 3 for _ in range(3)]
    for p in points:
        q = [p[i] - mean[i] for i in range(3)]
        for r in range(3):
            for col in range(3):
                c[r][col] += q[r] * q[col]
    v = [0.577350269, 0.577350269, 0.577350269]
    for _ in range(32):
        w = [sum(c[r][k] * v[k] for k in range(3)) for r in range(3)]
        length = math.sqrt(sum(x * x for x in w))
        if length < 1e-12:
            break
        v = [x / length for x in w]
    return tuple(v)


def parse_obj(path):
    verts = []
    faces = []
    current_object = ""
    current_group = ""
    current_material = ""

    for raw in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        s = raw.strip()
        if s.startswith("v "):
            parts = s.split()
            if len(parts) >= 4:
                verts.append(tuple(map(float, parts[1:4])))
        elif s.startswith("o "):
            current_object = s[2:].strip()
        elif s.startswith("g "):
            current_group = s[2:].strip()
        elif s.startswith("usemtl "):
            current_material = s[7:].strip()
        elif s.startswith("f "):
            idx = []
            for token in s.split()[1:]:
                head = token.split("/", 1)[0]
                if not head:
                    continue
                i = int(head)
                if i < 0:
                    i = len(verts) + i
                else:
                    i -= 1
                idx.append(i)
            if len(idx) >= 3:
                faces.append((idx, current_object, current_group, current_material))
    return verts, faces


def main():
    if len(sys.argv) != 2:
        print("Usage: analyze_obj_geometry.py <obj>")
        return 2

    path = pathlib.Path(sys.argv[1])
    verts, faces = parse_obj(path)
    print(f"FILE {path}")
    print(f"vertices={len(verts)} faces={len(faces)}")

    used = set()
    dsu = DSU(len(verts))
    by_object = defaultdict(set)
    by_group = defaultdict(set)
    by_material = defaultdict(set)

    for idx, obj, grp, mat in faces:
        for i in idx:
            used.add(i)
            if obj:
                by_object[obj].add(i)
            if grp:
                by_group[grp].add(i)
            if mat:
                by_material[mat].add(i)
        for i in idx[1:]:
            dsu.union(idx[0], i)

    def print_buckets(label, buckets):
        print(f"\n{label}")
        for name, ids in sorted(buckets.items()):
            pts = [verts[i] for i in ids]
            lo, hi, center, extent = bbox(pts)
            print(
                f"{name}: n={len(ids)} "
                f"center=({center[0]:.6f},{center[1]:.6f},{center[2]:.6f}) "
                f"extent=({extent[0]:.6f},{extent[1]:.6f},{extent[2]:.6f})"
            )

    print_buckets("OBJECTS", by_object)
    if by_group:
        print_buckets("GROUPS", by_group)
    print_buckets("MATERIALS", by_material)

    comps = defaultdict(set)
    comp_faces = defaultdict(int)
    comp_materials = defaultdict(set)
    for idx, obj, grp, mat in faces:
        root = dsu.find(idx[0])
        comp_faces[root] += 1
        if mat:
            comp_materials[root].add(mat)
        for i in idx:
            comps[root].add(i)

    rows = []
    for root, ids in comps.items():
        pts = [verts[i] for i in ids]
        lo, hi, center, extent = bbox(pts)
        axis = principal_axis(pts)
        rows.append((
            len(ids), comp_faces[root], center, extent, lo, hi, axis,
            sorted(comp_materials[root])
        ))
    rows.sort(reverse=True, key=lambda r: (r[0], r[1]))

    print("\nCONNECTED_COMPONENTS")
    for n, nf, center, extent, lo, hi, axis, mats in rows:
        print(
            f"n={n:4d} f={nf:4d} "
            f"center=({center[0]: .6f},{center[1]: .6f},{center[2]: .6f}) "
            f"extent=({extent[0]:.6f},{extent[1]:.6f},{extent[2]:.6f}) "
            f"axis=({axis[0]: .4f},{axis[1]: .4f},{axis[2]: .4f}) "
            f"mats={','.join(mats)}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
