#!/usr/bin/env python3
import argparse
import math
import re
from pathlib import Path

PRIM_RE = re.compile(r"^#\s*prim\s+\d+\s+src\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s*$")


def read_export(path: Path):
    source_positions = {}
    pending_sources = None
    pending_vertices = []

    with path.open("r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            m = PRIM_RE.match(line)
            if m:
                pending_sources = tuple(int(m.group(i)) for i in range(1, 4))
                pending_vertices = []
                continue

            if pending_sources is not None and line.startswith("v "):
                parts = line.split()
                if len(parts) >= 4:
                    pending_vertices.append(tuple(float(v) for v in parts[1:4]))

                if len(pending_vertices) == 3:
                    for source, pos in zip(pending_sources, pending_vertices):
                        if source < 0:
                            continue
                        accum = source_positions.setdefault(
                            source, [0.0, 0.0, 0.0, 0])
                        accum[0] += pos[0]
                        accum[1] += pos[1]
                        accum[2] += pos[2]
                        accum[3] += 1

                    pending_sources = None
                    pending_vertices = []

    result = {}
    for source, accum in source_positions.items():
        if accum[3]:
            result[source] = (
                accum[0] / accum[3],
                accum[1] / accum[3],
                accum[2] / accum[3],
            )

    if not result:
        raise RuntimeError(
            "No '# prim N src A B C' data found. Export Crash again with the current build.")

    return result


def read_obj_vertices(path: Path):
    vertices = []
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if not line.startswith("v "):
                continue
            parts = line.split()
            if len(parts) < 4:
                continue
            vertices.append(tuple(float(v) for v in parts[1:4]))

    if not vertices:
        raise RuntimeError("body_patch.obj has no vertices")

    return vertices


def distance_sq(a, b):
    return sum((a[i] - b[i]) ** 2 for i in range(3))


def make_binding(point, source_positions):
    nearest = sorted(
        source_positions.items(),
        key=lambda item: distance_sq(point, item[1])
    )[:3]

    if not nearest:
        raise RuntimeError("No source anchors available")

    while len(nearest) < 3:
        nearest.append(nearest[-1])

    d = [math.sqrt(distance_sq(point, item[1])) for item in nearest]

    if d[0] < 1e-6:
        # Auto-generated cap vertices usually sit exactly on a retail source
        # vertex. Repeat that source for all three slots so runtime capture
        # does not unnecessarily depend on two unrelated zero-weight anchors.
        nearest = [nearest[0], nearest[0], nearest[0]]
        weights = [1.0, 0.0, 0.0]
    else:
        inv = [1.0 / max(value, 1e-6) for value in d]
        total = sum(inv)
        weights = [value / total for value in inv]

    base = [
        sum(nearest[i][1][axis] * weights[i] for i in range(3))
        for axis in range(3)
    ]
    offset = [point[axis] - base[axis] for axis in range(3)]

    return [item[0] for item in nearest], weights, offset


def main():
    parser = argparse.ArgumentParser(
        description="Build Crash Forge vanilla body-patch bindings.")
    parser.add_argument("retail_export", type=Path,
                        help="Crash Forge debug OBJ containing '# prim ... src ...' comments")
    parser.add_argument("body_patch_obj", type=Path,
                        help="Body patch OBJ modeled in the same exported CTR local space")
    parser.add_argument("output_bind", type=Path,
                        help="Destination body_patch.bind")
    args = parser.parse_args()

    source_positions = read_export(args.retail_export)
    patch_vertices = read_obj_vertices(args.body_patch_obj)

    args.output_bind.parent.mkdir(parents=True, exist_ok=True)
    with args.output_bind.open("w", encoding="utf-8", newline="\n") as out:
        out.write("# Crash Forge Racing vanilla body patch bindings\n")
        out.write("# v patchVertex srcA srcB srcC wA wB wC offX offY offZ\n")

        for index, point in enumerate(patch_vertices, start=1):
            anchors, weights, offset = make_binding(point, source_positions)
            out.write(
                "v {} {} {} {} {:.9g} {:.9g} {:.9g} {:.9g} {:.9g} {:.9g}\n".format(
                    index,
                    anchors[0], anchors[1], anchors[2],
                    weights[0], weights[1], weights[2],
                    offset[0], offset[1], offset[2],
                )
            )

    print(
        f"Wrote {len(patch_vertices)} bindings using "
        f"{len(source_positions)} animated retail source vertices -> {args.output_bind}"
    )


if __name__ == "__main__":
    main()
