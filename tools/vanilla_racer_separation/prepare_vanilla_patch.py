#!/usr/bin/env python3
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

META_RE = re.compile(r"^#\s*character=([^\s]+)\s+model_header=([^\s]+)\s*$")


def read_meta(export_path: Path):
    with export_path.open("r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            m = META_RE.match(raw.strip())
            if m:
                return m.group(1), m.group(2)
    raise RuntimeError(
        "Export is missing '# character=<slug> model_header=<header>' metadata"
    )


def run(args):
    print("+", " ".join(str(x) for x in args))
    subprocess.run(args, check=True)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Build, bind and validate a Crash Forge vanilla-racer body patch "
            "for the exact exported model header."
        )
    )
    parser.add_argument("retail_export", type=Path)
    parser.add_argument("kart_mask", type=Path)
    parser.add_argument(
        "--assets-root",
        type=Path,
        required=True,
        help="Game assets folder that contains mods/",
    )
    parser.add_argument(
        "--body-patch",
        type=Path,
        help=(
            "Use an existing hand-edited body_patch.obj instead of generating "
            "the conservative interface cap automatically."
        ),
    )
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    tools_dir = script_dir.parent
    repo_root = tools_dir.parent

    export_path = args.retail_export.resolve()
    mask_path = args.kart_mask.resolve()
    assets_root = args.assets_root.resolve()

    if not export_path.is_file():
        raise RuntimeError(f"Retail export not found: {export_path}")
    if not mask_path.is_file():
        raise RuntimeError(f"Kart mask not found: {mask_path}")
    if not assets_root.is_dir():
        raise RuntimeError(f"Assets root not found: {assets_root}")

    character, header = read_meta(export_path)

    masks_root = assets_root / "mods" / "vanilla_racer_masks"
    patch_dir = masks_root / "patches" / character / header
    patch_dir.mkdir(parents=True, exist_ok=True)

    final_mask = masks_root / f"{character}_{header}.mask"
    body_obj = patch_dir / "body_patch.obj"
    body_bind = patch_dir / "body_patch.bind"

    shutil.copy2(mask_path, final_mask)

    if args.body_patch is not None:
        body_source = args.body_patch.resolve()
        if not body_source.is_file():
            raise RuntimeError(f"Body patch not found: {body_source}")
        if body_source != body_obj:
            shutil.copy2(body_source, body_obj)
        print(f"Using hand-edited body patch -> {body_obj}")
    else:
        run([
            sys.executable,
            str(script_dir / "auto_cap_body_patch.py"),
            str(export_path),
            str(final_mask),
            str(body_obj),
        ])

    run([
        sys.executable,
        str(tools_dir / "build_vanilla_body_patch.py"),
        str(export_path),
        str(body_obj),
        str(body_bind),
    ])

    run([
        sys.executable,
        str(script_dir / "validate_patch_set.py"),
        str(export_path),
        str(final_mask),
        str(body_obj),
        str(body_bind),
    ])

    print("")
    print("Patch set prepared:")
    print(f"  character: {character}")
    print(f"  model header: {header}")
    print(f"  mask: {final_mask}")
    print(f"  body: {body_obj}")
    print(f"  bind: {body_bind}")
    print("")
    print(
        "The runtime will still fail safe: if any asset is missing/invalid or "
        "the replacement kart fails to load, the embedded retail kart remains."
    )


if __name__ == "__main__":
    main()
