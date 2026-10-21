"""Command-line front end for Crash Forge MIDI/CSEQ tooling."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from cseq_format import (
    CseqError,
    dump_pack_json,
    extract_pack_from_hwl,
    parse_howl_header,
    parse_pack,
    rebuild_preserving_song_data,
)
from instrument_map import DEFAULT_AUDIT_DIR, export_catalog_json, load_retail_catalog
from midi_reader import MidiError, read_midi, summarize
from validator import validate_midi


DEFAULT_HWL = DEFAULT_AUDIT_DIR / "KART.HWL"


def cmd_inspect_midi(args: argparse.Namespace) -> int:
    midi = read_midi(args.midi)
    data = summarize(midi)
    data["validation"] = validate_midi(midi).to_dict()
    text = json.dumps(data, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


def cmd_dump_pack(args: argparse.Namespace) -> int:
    hwl = Path(args.hwl).read_bytes()
    raw = extract_pack_from_hwl(hwl, args.pack)
    pack = parse_pack(raw)
    text = dump_pack_json(pack, args.out)
    if not args.out:
        print(text)
    else:
        print(f"pack {args.pack}: {pack.song_size} bytes -> {args.out}")
    return 0


def cmd_roundtrip(args: argparse.Namespace) -> int:
    hwl = Path(args.hwl).read_bytes()
    header = parse_howl_header(hwl)
    ids = range(header["numSequences"]) if args.all else [args.pack]
    failures = 0

    for pack_id in ids:
        raw = extract_pack_from_hwl(hwl, pack_id)
        parsed = parse_pack(raw)
        rebuilt = rebuild_preserving_song_data(parsed)
        ok = raw == rebuilt
        print(
            f"{pack_id:02d}: {'OK' if ok else 'FAIL'} "
            f"size={len(raw)} songs={parsed.num_songs} "
            f"inst={parsed.num_long_samples} drums={parsed.num_short_samples}"
        )
        failures += 0 if ok else 1

    if failures:
        print(f"round-trip failures: {failures}", file=sys.stderr)
        return 2
    return 0


def cmd_catalog(args: argparse.Namespace) -> int:
    catalog = load_retail_catalog(args.audit)
    print(
        f"retail instruments={len(catalog.instruments)} "
        f"drums={len(catalog.drums)} mappings={len(catalog.local_map)}"
    )
    if args.out:
        export_catalog_json(args.out, args.audit)
        print(f"wrote {args.out}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Crash Forge Racing MIDI/CSEQ research and build tool"
    )
    sub = p.add_subparsers(dest="command", required=True)

    x = sub.add_parser("inspect-midi", help="inspect and validate a Type 0/1 MIDI")
    x.add_argument("midi")
    x.add_argument("--out", help="optional JSON report")
    x.set_defaults(func=cmd_inspect_midi)

    x = sub.add_parser("dump-pack", help="dump a retail CSEQ pack from KART.HWL")
    x.add_argument("--hwl", default=str(DEFAULT_HWL))
    x.add_argument("--pack", type=int, required=True)
    x.add_argument("--out", help="optional JSON output")
    x.set_defaults(func=cmd_dump_pack)

    x = sub.add_parser(
        "roundtrip",
        help="verify parser/serializer against one or all retail CSEQ packs",
    )
    x.add_argument("--hwl", default=str(DEFAULT_HWL))
    group = x.add_mutually_exclusive_group(required=True)
    group.add_argument("--pack", type=int)
    group.add_argument("--all", action="store_true")
    x.set_defaults(func=cmd_roundtrip)

    x = sub.add_parser("catalog", help="inspect/export global retail instrument catalog")
    x.add_argument("--audit", default=str(DEFAULT_AUDIT_DIR))
    x.add_argument("--out", help="optional JSON catalog")
    x.set_defaults(func=cmd_catalog)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (CseqError, MidiError, ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
