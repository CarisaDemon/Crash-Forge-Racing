"""Build the isolated in-game CSEQ liberation smoke-test package.

The test deliberately targets Crash Cove (level_03) while using a melodic
instrument definition sourced from Cortex Castle. If it plays in Crash Cove,
the global HOWL sample path is doing real cross-map work.
"""
from __future__ import annotations

from pathlib import Path
import sys

from cseq_encoder import build_simple_retail_project
from instrument_map import load_retail_catalog
from midi_reader import MidiEvent, MidiFile
from package_builder import build_music_package


def make_test_midi() -> MidiFile:
    events: list[MidiEvent] = [
        MidiEvent(0, 0, 0, "tempo", a=500000),
        MidiEvent(0, 0, 1, "program_change", channel=0, a=0),
        MidiEvent(0, 0, 2, "volume", channel=0, a=7, b=108),
        MidiEvent(0, 0, 3, "pan", channel=0, a=10, b=64),
    ]

    # A short, obvious two-bar phrase that loops in the game.
    notes = (60, 64, 67, 72, 67, 64, 62, 60)
    tick = 0
    order = len(events)
    for note in notes:
        events.append(MidiEvent(tick, 0, order, "note_on", channel=0, a=note, b=100))
        order += 1
        tick += 96
        events.append(MidiEvent(tick, 0, order, "note_off", channel=0, a=note, b=64))
        order += 1

    return MidiFile(
        format=0,
        ticks_per_quarter=96,
        track_count=1,
        events=events,
        warnings=[],
    )


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python make_liberation_test_package.py <assets/mods/music directory>")
        return 2

    output_root = Path(sys.argv[1])
    output_root.mkdir(parents=True, exist_ok=True)

    catalog = load_retail_catalog()
    instrument = next(x for x in catalog.instruments if x.global_id == 50)
    midi = make_test_midi()
    cseq = build_simple_retail_project(
        midi,
        channel_to_instrument={0: instrument},
        drum_note_to_instrument={},
    )

    package = build_music_package(
        output_root,
        slug="cseq_liberation_test",
        display_name="CSEQ Liberation Test",
        author="Crash Forge Test",
        cseq_bytes=cseq,
        loop=True,
        target="level_03",
    )

    print(f"Package: {package}")
    print(
        "Instrument: "
        f"{catalog.instrument_name(instrument.global_id)} "
        f"(global {instrument.global_id}, SPU {instrument.spu_index})"
    )
    print("Target: level_03 | CRASH_COVE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
