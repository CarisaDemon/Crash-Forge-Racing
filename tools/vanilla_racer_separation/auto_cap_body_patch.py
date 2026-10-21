#!/usr/bin/env python3
"""
Build a minimal animated body-cap OBJ from a Crash Forge retail debug export
and a primitive mask.

The selected/masked faces are the original kart. The tool finds topology edges
shared by a masked kart face and a retained character face, reconstructs the
resulting hole loops using retail source-vertex indices, and triangulates those
loops. The output keeps debug-export XYZRGB vertex colors.

This is intentionally a conservative first-pass patch: it closes only the
character/kart interface. The replacement kart normally covers most of the cap,
while body_patch.bind makes the boundary follow the original vertex animation.
"""

import argparse
import math
import re
from collections import defaultdict
from pathlib import Path

PRIM_RE = re.compile(
    r"^#\s*prim\s+(\d+)\s+src\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s*$"
)


def vadd(a, b):
    return tuple(a[i] + b[i] for i in range(3))


def vsub(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def vcross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def vlen2(v):
    return sum(x * x for x in v)


def parse_export(path: Path):
    triangles = {}
    pos_accum = defaultdict(lambda: [0.0, 0.0, 0.0, 0])
    col_accum = defaultdict(lambda: [0.0, 0.0, 0.0, 0])

    pending_prim = None
    pending_sources = None
    pending_vertices = []

    with path.open("r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            m = PRIM_RE.match(line)
            if m:
                pending_prim = int(m.group(1))
                pending_sources = tuple(int(m.group(i)) for i in range(2, 5))
                pending_vertices = []
                continue

            if pending_sources is None or not line.startswith("v "):
                continue

            parts = line.split()
            if len(parts) < 4:
                continue

            pos = tuple(float(parts[i]) for i in range(1, 4))
            color = (1.0, 1.0, 1.0)
            if len(parts) >= 7:
                color = tuple(float(parts[i]) for i in range(4, 7))
            pending_vertices.append((pos, color))

            if len(pending_vertices) != 3:
                continue

            triangles[pending_prim] = {
                "sources": pending_sources,
                "vertices": tuple(pending_vertices),
            }

            for source, (pos, color) in zip(pending_sources, pending_vertices):
                if source < 0:
                    continue
                pa = pos_accum[source]
                ca = col_accum[source]
                for axis in range(3):
                    pa[axis] += pos[axis]
                    ca[axis] += color[axis]
                pa[3] += 1
                ca[3] += 1

            pending_prim = None
            pending_sources = None
            pending_vertices = []

    if not triangles:
        raise RuntimeError(
            "No '# prim N src A B C' triangles found. Export again with the current build."
        )

    positions = {}
    colors = {}
    for source, accum in pos_accum.items():
        n = accum[3]
        if n:
            positions[source] = tuple(accum[i] / n for i in range(3))
    for source, accum in col_accum.items():
        n = accum[3]
        if n:
            colors[source] = tuple(
                max(0.0, min(1.0, accum[i] / n)) for i in range(3)
            )

    return triangles, positions, colors


def parse_mask(path: Path):
    result = set()
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.split("#", 1)[0].split(";", 1)[0].strip()
            if not line:
                continue
            if "-" in line:
                a, b = line.split("-", 1)
                first, last = int(a.strip()), int(b.strip())
                if first < 0 or last < first:
                    raise ValueError(f"Invalid range: {line}")
                result.update(range(first, last + 1))
            else:
                value = int(line)
                if value < 0:
                    raise ValueError(f"Invalid primitive: {line}")
                result.add(value)
    if not result:
        raise RuntimeError("Mask contains no primitives")
    return result


def interface_edges(triangles, masked):
    edge_users = defaultdict(list)

    for prim, tri in triangles.items():
        src = tri["sources"]
        if min(src) < 0:
            continue
        is_masked = prim in masked
        for a, b in ((src[0], src[1]), (src[1], src[2]), (src[2], src[0])):
            key = (a, b) if a < b else (b, a)
            edge_users[key].append((prim, is_masked, (a, b)))

    boundary = set()
    for key, users in edge_users.items():
        has_masked = any(u[1] for u in users)
        has_body = any(not u[1] for u in users)
        if has_masked and has_body:
            boundary.add(key)

    if not boundary:
        raise RuntimeError(
            "No character/kart interface edges found. Check that the mask includes kart faces only."
        )
    return boundary


def connected_edge_components(edges):
    by_vertex = defaultdict(set)
    for edge in edges:
        a, b = edge
        by_vertex[a].add(edge)
        by_vertex[b].add(edge)

    remaining = set(edges)
    components = []
    while remaining:
        seed = remaining.pop()
        comp = {seed}
        stack = [seed]
        while stack:
            a, b = stack.pop()
            for vertex in (a, b):
                for edge in by_vertex[vertex]:
                    if edge in remaining:
                        remaining.remove(edge)
                        comp.add(edge)
                        stack.append(edge)
        components.append(comp)
    return components


def order_loop(edges):
    adjacency = defaultdict(list)
    for a, b in edges:
        adjacency[a].append(b)
        adjacency[b].append(a)

    bad = [v for v, n in adjacency.items() if len(n) != 2]
    if bad:
        raise RuntimeError(
            "Non-loop interface topology at source vertices: "
            + ", ".join(map(str, bad[:12]))
        )

    start = min(adjacency)
    loop = [start]
    previous = None
    current = start

    while True:
        options = adjacency[current]
        nxt = options[0] if options[0] != previous else options[1]
        if nxt == start:
            break
        if nxt in loop:
            raise RuntimeError("Interface loop self-intersects/repeats a vertex")
        loop.append(nxt)
        previous, current = current, nxt

    if len(loop) < 3:
        raise RuntimeError("Interface loop has fewer than 3 vertices")
    return loop


def dominant_projection(loop, positions):
    # Newell-like accumulated normal.
    normal = [0.0, 0.0, 0.0]
    for i, src in enumerate(loop):
        p = positions[src]
        q = positions[loop[(i + 1) % len(loop)]]
        normal[0] += (p[1] - q[1]) * (p[2] + q[2])
        normal[1] += (p[2] - q[2]) * (p[0] + q[0])
        normal[2] += (p[0] - q[0]) * (p[1] + q[1])

    drop = max(range(3), key=lambda axis: abs(normal[axis]))
    axes = [axis for axis in range(3) if axis != drop]
    points = [(positions[src][axes[0]], positions[src][axes[1]]) for src in loop]
    return points


def signed_area_2d(points):
    return 0.5 * sum(
        points[i][0] * points[(i + 1) % len(points)][1]
        - points[(i + 1) % len(points)][0] * points[i][1]
        for i in range(len(points))
    )


def cross2(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (
        b[1] - a[1]
    ) * (c[0] - a[0])


def point_in_triangle(p, a, b, c, orientation):
    ab = cross2(a, b, p) * orientation
    bc = cross2(b, c, p) * orientation
    ca = cross2(c, a, p) * orientation
    eps = -1e-9
    return ab >= eps and bc >= eps and ca >= eps


def triangulate_loop(loop, positions):
    pts = dominant_projection(loop, positions)
    area = signed_area_2d(pts)
    if abs(area) < 1e-9:
        # Extremely degenerate projection: conservative fan.
        return [(loop[0], loop[i], loop[i + 1]) for i in range(1, len(loop) - 1)]

    orientation = 1.0 if area > 0 else -1.0
    remaining = list(range(len(loop)))
    result = []
    guard = len(loop) * len(loop) + 16

    while len(remaining) > 3 and guard > 0:
        guard -= 1
        clipped = False
        for k in range(len(remaining)):
            ia = remaining[(k - 1) % len(remaining)]
            ib = remaining[k]
            ic = remaining[(k + 1) % len(remaining)]
            a, b, c = pts[ia], pts[ib], pts[ic]

            if cross2(a, b, c) * orientation <= 1e-9:
                continue

            if any(
                point_in_triangle(pts[j], a, b, c, orientation)
                for j in remaining
                if j not in (ia, ib, ic)
            ):
                continue

            result.append((loop[ia], loop[ib], loop[ic]))
            del remaining[k]
            clipped = True
            break

        if not clipped:
            # Non-simple or strongly non-planar. Fall back to a fan so the
            # fail-safe runtime can still be tested; the validator will report it.
            root = remaining[0]
            for i in range(1, len(remaining) - 1):
                result.append(
                    (loop[root], loop[remaining[i]], loop[remaining[i + 1]])
                )
            return result

    if len(remaining) == 3:
        result.append(tuple(loop[i] for i in remaining))
    return result


def write_obj(path, triangles_out, positions, colors, double_sided):
    used = sorted({src for tri in triangles_out for src in tri})
    index = {src: i + 1 for i, src in enumerate(used)}

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as out:
        out.write("# Crash Forge Racing automatic vanilla body cap\n")
        out.write("# vertices use retail local coordinates and averaged XYZRGB\n")
        for src in used:
            p = positions[src]
            c = colors.get(src, (0.65, 0.65, 0.65))
            out.write(
                "v {:.9g} {:.9g} {:.9g} {:.9g} {:.9g} {:.9g}\n".format(
                    p[0], p[1], p[2], c[0], c[1], c[2]
                )
            )

        for tri in triangles_out:
            a, b, c = (index[s] for s in tri)
            out.write(f"f {a} {b} {c}\n")
            if double_sided:
                out.write(f"f {c} {b} {a}\n")

    return len(used)


def main():
    parser = argparse.ArgumentParser(
        description="Auto-cap the exposed body hole left after masking a vanilla CTR kart."
    )
    parser.add_argument("retail_export", type=Path)
    parser.add_argument("kart_mask", type=Path)
    parser.add_argument("output_obj", type=Path)
    parser.add_argument(
        "--single-sided",
        action="store_true",
        help="Do not duplicate reversed cap triangles.",
    )
    args = parser.parse_args()

    triangles, positions, colors = parse_export(args.retail_export)
    masked = parse_mask(args.kart_mask)

    missing = sorted(p for p in masked if p not in triangles)
    if missing:
        raise RuntimeError(
            "Mask references primitives not present in export: "
            + ", ".join(map(str, missing[:20]))
        )

    boundary = interface_edges(triangles, masked)
    components = connected_edge_components(boundary)

    caps = []
    for comp in components:
        loop = order_loop(comp)
        for src in loop:
            if src not in positions:
                raise RuntimeError(f"Missing position for retail source vertex {src}")
        caps.extend(triangulate_loop(loop, positions))

    if not caps:
        raise RuntimeError("No cap triangles generated")

    vertex_count = write_obj(
        args.output_obj,
        caps,
        positions,
        colors,
        double_sided=not args.single_sided,
    )

    print(
        f"Generated {len(components)} interface loop(s), "
        f"{len(caps)} cap triangles, {vertex_count} unique vertices -> {args.output_obj}"
    )


if __name__ == "__main__":
    main()
