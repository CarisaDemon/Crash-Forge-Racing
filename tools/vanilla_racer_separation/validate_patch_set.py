#!/usr/bin/env python3
import argparse
import re
from pathlib import Path

PRIM_RE = re.compile(
    r"^#\s*prim\s+(\d+)\s+src\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s*$"
)


def read_export(path):
    prims = {}
    sources = set()
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            m = PRIM_RE.match(raw.strip())
            if not m:
                continue
            prim = int(m.group(1))
            src = tuple(int(m.group(i)) for i in range(2, 5))
            prims[prim] = src
            sources.update(v for v in src if v >= 0)
    if not prims:
        raise RuntimeError("Retail export has no primitive/source metadata")
    return prims, sources


def read_mask(path):
    result = set()
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.split("#", 1)[0].split(";", 1)[0].strip()
            if not line:
                continue
            if "-" in line:
                a, b = (int(x.strip()) for x in line.split("-", 1))
                if a < 0 or b < a:
                    raise RuntimeError(f"Invalid mask range: {line}")
                result.update(range(a, b + 1))
            else:
                value = int(line)
                if value < 0:
                    raise RuntimeError(f"Invalid mask primitive: {line}")
                result.add(value)
    if not result:
        raise RuntimeError("Mask is empty")
    return result


def read_obj(path):
    vertex_count = 0
    face_count = 0
    referenced = set()
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if line.startswith("v "):
                parts = line.split()
                if len(parts) not in (4, 7):
                    raise RuntimeError(
                        f"Unsupported OBJ vertex at line: {line[:120]}"
                    )
                vertex_count += 1
            elif line.startswith("f "):
                parts = line.split()[1:]
                if len(parts) < 3:
                    raise RuntimeError("OBJ face has fewer than 3 vertices")
                face_count += len(parts) - 2
                for token in parts:
                    raw_index = token.split("/", 1)[0]
                    idx = int(raw_index)
                    if idx <= 0:
                        raise RuntimeError(
                            "Validator expects positive OBJ vertex indices"
                        )
                    referenced.add(idx)

    if vertex_count <= 0 or face_count <= 0:
        raise RuntimeError("body_patch.obj has no usable geometry")
    if referenced and max(referenced) > vertex_count:
        raise RuntimeError("body_patch.obj references a missing vertex")
    return vertex_count, face_count


def read_bind(path, vertex_count, valid_sources):
    seen = set()
    source_refs = set()

    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) != 11 or parts[0] != "v":
                raise RuntimeError(
                    f"Invalid bind line {line_no}: {raw.strip()}"
                )

            patch_vertex = int(parts[1])
            src = tuple(int(parts[i]) for i in (2, 3, 4))
            weights = tuple(float(parts[i]) for i in (5, 6, 7))
            offsets = tuple(float(parts[i]) for i in (8, 9, 10))

            if patch_vertex < 1 or patch_vertex > vertex_count:
                raise RuntimeError(
                    f"Bind vertex {patch_vertex} outside OBJ range"
                )
            if patch_vertex in seen:
                raise RuntimeError(
                    f"Duplicate bind for patch vertex {patch_vertex}"
                )
            if any(s not in valid_sources for s in src):
                bad = [s for s in src if s not in valid_sources]
                raise RuntimeError(
                    f"Bind vertex {patch_vertex} references unknown retail source(s): {bad}"
                )
            if any(w < 0.0 for w in weights):
                raise RuntimeError(
                    f"Bind vertex {patch_vertex} has a negative weight"
                )
            total = sum(weights)
            if total <= 1e-8:
                raise RuntimeError(
                    f"Bind vertex {patch_vertex} has zero total weight"
                )
            if any(abs(v) > 1e6 for v in offsets):
                raise RuntimeError(
                    f"Bind vertex {patch_vertex} has unreasonable offset"
                )

            seen.add(patch_vertex)
            source_refs.update(src)

    missing = [i for i in range(1, vertex_count + 1) if i not in seen]
    if missing:
        raise RuntimeError(
            "Missing bindings for OBJ vertices: "
            + ", ".join(map(str, missing[:20]))
        )

    return len(seen), len(source_refs)


def main():
    parser = argparse.ArgumentParser(
        description="Validate a Crash Forge vanilla racer mask/body-patch set."
    )
    parser.add_argument("retail_export", type=Path)
    parser.add_argument("kart_mask", type=Path)
    parser.add_argument("body_patch_obj", type=Path)
    parser.add_argument("body_patch_bind", type=Path)
    args = parser.parse_args()

    prims, sources = read_export(args.retail_export)
    mask = read_mask(args.kart_mask)
    missing_prims = sorted(mask.difference(prims))
    if missing_prims:
        raise RuntimeError(
            "Mask references primitive(s) missing from export: "
            + ", ".join(map(str, missing_prims[:20]))
        )

    vertex_count, face_count = read_obj(args.body_patch_obj)
    bind_count, bind_sources = read_bind(
        args.body_patch_bind, vertex_count, sources
    )

    print("Vanilla patch set OK")
    print(f"  retail primitives: {len(prims)}")
    print(f"  masked kart primitives: {len(mask)}")
    print(f"  retail source vertices: {len(sources)}")
    print(f"  patch OBJ: {vertex_count} vertices, {face_count} triangles")
    print(f"  bindings: {bind_count} vertices using {bind_sources} retail anchors")


if __name__ == "__main__":
    main()
