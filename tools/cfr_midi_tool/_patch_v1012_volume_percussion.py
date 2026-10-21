from pathlib import Path
import re

root = Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools\cfr_midi_tool")

# ------------------------------------------------------------------
# cseq_encoder.py: preserve CC7 + CC11 as effective CSEQ channel volume
# ------------------------------------------------------------------
p = root / "cseq_encoder.py"
s = p.read_text(encoding="utf-8")

needle = '''def _u8_scaled(value_0_127: int) -> int:
    value_0_127 = max(0, min(127, int(value_0_127)))
    return min(255, value_0_127 * 2 + (1 if value_0_127 == 127 else 0))


'''
if "_effective_volume_u8" not in s:
    repl = needle + '''def _effective_volume_u8(channel_volume: int, expression: int) -> int:
    """Combine MIDI CC7 and CC11 into CTR's single sequence-volume value."""
    channel_volume = max(0, min(127, int(channel_volume)))
    expression = max(0, min(127, int(expression)))
    effective = (channel_volume * expression + 63) // 127
    return _u8_scaled(effective)


'''
    if needle not in s:
        raise SystemExit("encoder: _u8_scaled marker missing")
    s = s.replace(needle, repl, 1)

s = s.replace(
    'and e.kind in ("note_on", "note_off", "program_change", "volume", "pan")',
    'and e.kind in ("note_on", "note_off", "program_change", "volume", "expression", "pan")',
    1,
)

# Three sequence builders initialize volume state.
old_state = '''    current_volume = 0xFF
    current_pan = 0x80
'''
new_state = '''    current_channel_volume = 127
    current_expression = 127
    current_volume = _effective_volume_u8(
        current_channel_volume, current_expression
    )
    current_pan = 0x80
'''
count = s.count(old_state)
if count != 3:
    raise SystemExit(f"encoder: expected 3 volume-state blocks, found {count}")
s = s.replace(old_state, new_state)

# Melodic + zoned melodic volume handlers.
old_melodic = '''        elif event.kind == "volume":
            current_volume = _u8_scaled(int(event.b or 0))
            out += _event(delta, 0x06, current_volume)
            last_tick = event.tick
        elif event.kind == "pan":
'''
new_melodic = '''        elif event.kind == "volume":
            current_channel_volume = int(event.b or 0)
            current_volume = _effective_volume_u8(
                current_channel_volume, current_expression
            )
            out += _event(delta, 0x06, current_volume)
            last_tick = event.tick
        elif event.kind == "expression":
            current_expression = int(event.b or 0)
            current_volume = _effective_volume_u8(
                current_channel_volume, current_expression
            )
            out += _event(delta, 0x06, current_volume)
            last_tick = event.tick
        elif event.kind == "pan":
'''
count = s.count(old_melodic)
if count != 2:
    raise SystemExit(f"encoder: expected 2 melodic volume handlers, found {count}")
s = s.replace(old_melodic, new_melodic)

old_drum_filter = '''            if e.channel == channel and e.kind in ("note_on", "note_off", "volume", "pan")
'''
new_drum_filter = '''            if e.channel == channel and e.kind in ("note_on", "note_off", "volume", "expression", "pan")
'''
if old_drum_filter not in s:
    raise SystemExit("encoder: drum event filter missing")
s = s.replace(old_drum_filter, new_drum_filter, 1)

old_drum = '''        if event.kind == "volume":
            current_volume = _u8_scaled(int(event.b or 0))
            out += _event(delta, 0x06, current_volume)
            last_tick = event.tick
        elif event.kind == "pan":
'''
new_drum = '''        if event.kind == "volume":
            current_channel_volume = int(event.b or 0)
            current_volume = _effective_volume_u8(
                current_channel_volume, current_expression
            )
            out += _event(delta, 0x06, current_volume)
            last_tick = event.tick
        elif event.kind == "expression":
            current_expression = int(event.b or 0)
            current_volume = _effective_volume_u8(
                current_channel_volume, current_expression
            )
            out += _event(delta, 0x06, current_volume)
            last_tick = event.tick
        elif event.kind == "pan":
'''
if old_drum not in s:
    raise SystemExit("encoder: drum volume handler missing")
s = s.replace(old_drum, new_drum, 1)
p.write_text(s, encoding="utf-8")

# ------------------------------------------------------------------
# validator.py: CC11 now supported
# ------------------------------------------------------------------
p = root / "validator.py"
s = p.read_text(encoding="utf-8")
warning = '''    if any(e.kind == "expression" for e in midi.events):
        issues.append(
            ValidationIssue(
                "warning",
                "EXPRESSION_NOT_ENCODED",
                "MIDI expression (CC11) is read, but the MVP encoder does not emit it yet.",
            )
        )

'''
if warning in s:
    s = s.replace(warning, "", 1)
p.write_text(s, encoding="utf-8")

# ------------------------------------------------------------------
# song_preview.py: CC7*CC11 automation while notes are already sounding
# ------------------------------------------------------------------
p = root / "song_preview.py"
s = p.read_text(encoding="utf-8")

if "channel: int\n    start_seconds" not in s:
    old = '''@dataclass(frozen=True)
class _Voice:
    start_seconds: float
'''
    new = '''@dataclass(frozen=True)
class _Voice:
    channel: int
    start_seconds: float
'''
    if old not in s:
        raise SystemExit("preview: _Voice marker missing")
    s = s.replace(old, new, 1)

# Add channel=ch to all current _Voice constructors.
if "channel=ch," not in s:
    s, n = re.subn(
        r'(_Voice\(\n)(\s+)(start_seconds=)',
        r'\1\2channel=ch,\n\2\3',
        s,
    )
    if n != 6:
        raise SystemExit(f"preview: expected 6 voice constructors, patched {n}")

if "def _channel_volume_automation(" not in s:
    marker = '''def ctr_note_pitch(base_pitch: int, cseq_note: int) -> int:
'''
    helper = '''def _channel_volume_automation(
    midi: MidiFile,
) -> dict[int, list[tuple[float, float]]]:
    """Build stepwise effective CC7*CC11 gain curves per MIDI channel."""
    volume = {ch: 127 for ch in range(16)}
    expression = {ch: 127 for ch in range(16)}
    curves = {ch: [(0.0, 1.0)] for ch in range(16)}

    for event, seconds in _timed_events(midi):
        ch = event.channel
        if ch is None or event.b is None:
            continue

        if event.kind == "volume":
            volume[ch] = max(0, min(127, int(event.b)))
        elif event.kind == "expression":
            expression[ch] = max(0, min(127, int(event.b)))
        else:
            continue

        gain = (
            float(volume[ch]) * float(expression[ch])
            / float(127 * 127)
        )
        if abs(curves[ch][-1][0] - seconds) < 1e-9:
            curves[ch][-1] = (seconds, gain)
        elif abs(curves[ch][-1][1] - gain) > 1e-9:
            curves[ch].append((seconds, gain))

    return curves


def _apply_volume_automation(
    mono: np.ndarray,
    start_seconds: float,
    events: list[tuple[float, float]],
) -> np.ndarray:
    if mono.size == 0:
        return mono

    out = mono.copy()
    end_seconds = start_seconds + out.size / float(OUTPUT_RATE)

    current_gain = 1.0
    future: list[tuple[float, float]] = []
    for seconds, gain in events:
        if seconds <= start_seconds + 1e-9:
            current_gain = gain
        elif seconds < end_seconds:
            future.append((seconds, gain))
        else:
            break

    cursor = 0
    for seconds, gain in future:
        frame = int(round((seconds - start_seconds) * OUTPUT_RATE))
        frame = max(cursor, min(out.size, frame))
        if frame > cursor:
            out[cursor:frame] *= current_gain
        current_gain = gain
        cursor = frame

    if cursor < out.size:
        out[cursor:] *= current_gain
    return out


'''
    if marker not in s:
        raise SystemExit("preview: ctr_note_pitch marker missing")
    s = s.replace(marker, helper + marker, 1)

old = '''    total_frames = max(1, int(latest * OUTPUT_RATE))
    left = np.zeros(total_frames, dtype=np.float32)
    right = np.zeros(total_frames, dtype=np.float32)

    for voice, mono in prepared:
'''
new = '''    total_frames = max(1, int(latest * OUTPUT_RATE))
    left = np.zeros(total_frames, dtype=np.float32)
    right = np.zeros(total_frames, dtype=np.float32)
    volume_automation = _channel_volume_automation(midi)

    for voice, mono in prepared:
'''
if old not in s:
    raise SystemExit("preview: mix setup marker missing")
s = s.replace(old, new, 1)

old = '''        mono = mono[: end - start]

        amp = (
            (max(0, min(127, voice.velocity)) / 127.0)
            * (max(0, min(127, voice.volume)) / 127.0)
            * max(0.0, min(1.0, voice.sample_gain))
            * _GLOBAL_GAIN
        )
'''
new = '''        mono = mono[: end - start]
        mono = _apply_volume_automation(
            mono,
            voice.start_seconds,
            volume_automation.get(voice.channel, [(0.0, 1.0)]),
        )

        amp = (
            (max(0, min(127, voice.velocity)) / 127.0)
            * max(0.0, min(1.0, voice.sample_gain))
            * _GLOBAL_GAIN
        )
'''
if old not in s:
    raise SystemExit("preview: amp marker missing")
s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")

# ------------------------------------------------------------------
# gui.py: all retail percussion also selectable for melodic channels
# ------------------------------------------------------------------
p = root / "gui.py"
s = p.read_text(encoding="utf-8")
s = s.replace('APP_VERSION = "1.0.11"', 'APP_VERSION = "1.0.12"', 1)

s = s.replace(
    "from instrument_map import load_retail_catalog",
    "from instrument_map import RetailInstrument, RetailDrum, load_retail_catalog",
    1,
)

old = '''        retail = [
            f"{x.global_id:03d} | {self.catalog.instrument_display(x.global_id)} | "
            f"GM {x.midi_program if x.midi_program >= 0 else '-'} | "
            f"transpose {x.midi_pitch:+d} | SPU {x.spu_index:03d}"
            for x in self.catalog.instruments
        ]
        return ["(None / Unassigned)"] + retail + self._sf2_option_values()
'''
new = '''        retail = [
            f"{x.global_id:03d} | {self.catalog.instrument_display(x.global_id)} | "
            f"GM {x.midi_program if x.midi_program >= 0 else '-'} | "
            f"transpose {x.midi_pitch:+d} | SPU {x.spu_index:03d}"
            for x in self.catalog.instruments
        ]
        percussion = [
            f"DRUM {x.global_id:03d} | {self.catalog.drum_display(x.global_id)} | "
            f"GM key {x.midi_key if x.midi_key >= 0 else '-'} | "
            f"SPU {x.spu_index:03d} | melodic-use"
            for x in self.catalog.drums
        ]
        return (
            ["(None / Unassigned)"]
            + retail
            + percussion
            + self._sf2_option_values()
        )
'''
if old not in s:
    raise SystemExit("gui: instrument options marker missing")
s = s.replace(old, new, 1)

old = '''    @staticmethod
    def _selected_global_id(value: str) -> int:
        if App._is_unassigned(value):
            raise ValueError("the mapping is unassigned")
        return int(value.split("|", 1)[0].strip())

'''
new = '''    @staticmethod
    def _is_retail_drum_melodic_value(value: str) -> bool:
        return value.strip().upper().startswith("DRUM ")

    @staticmethod
    def _selected_global_id(value: str) -> int:
        if App._is_unassigned(value):
            raise ValueError("the mapping is unassigned")
        head = value.split("|", 1)[0].strip()
        if head.upper().startswith("DRUM "):
            return int(head.split(None, 1)[1])
        return int(head)

    @staticmethod
    def _drum_as_melodic_instrument(item: RetailDrum) -> RetailInstrument:
        # Retail short/drum entries do not carry long-instrument ADSR fields.
        # Use the same neutral envelope used by imported SF2 instruments while
        # keeping the retail drum's real SPU sample, volume and pitch.
        return RetailInstrument(
            global_id=0x30000 + int(item.global_id),
            spu_index=int(item.spu_index),
            volume=int(item.volume),
            base_pitch=max(1, int(item.pitch)),
            ad=-32513,
            sr=8129,
            title=f"{item.label} (Percussion)",
            sample_name=item.sample_name,
            midi_program=-1,
            midi_pitch=0,
        )

'''
if old not in s:
    raise SystemExit("gui: selected_global_id marker missing")
s = s.replace(old, new, 1)

old = '''            gid = self._selected_global_id(value)
            item = next(x for x in self.catalog.instruments if x.global_id == gid)
            play_sample_preview(
                item.spu_index,
                ctr_note_pitch(item.base_pitch, midi_note - item.midi_pitch),
            )
'''
new = '''            gid = self._selected_global_id(value)
            if self._is_retail_drum_melodic_value(value):
                drum = next(x for x in self.catalog.drums if x.global_id == gid)
                semitones = midi_note - 60
                pitch = int(round(
                    max(1, drum.pitch) * (2.0 ** (semitones / 12.0))
                ))
                play_sample_preview(
                    drum.spu_index,
                    max(1, min(0xFFFF, pitch)),
                )
            else:
                item = next(
                    x for x in self.catalog.instruments
                    if x.global_id == gid
                )
                play_sample_preview(
                    item.spu_index,
                    ctr_note_pitch(
                        item.base_pitch,
                        midi_note - item.midi_pitch,
                    ),
                )
'''
if old not in s:
    raise SystemExit("gui: melodic preview marker missing")
s = s.replace(old, new, 1)

old = '''            channel_map[ch] = inst_by_id[self._selected_global_id(value)]
'''
new = '''            gid = self._selected_global_id(value)
            if self._is_retail_drum_melodic_value(value):
                channel_map[ch] = self._drum_as_melodic_instrument(
                    drum_by_id[gid]
                )
            else:
                channel_map[ch] = inst_by_id[gid]
'''
if old not in s:
    raise SystemExit("gui: preview channel map marker missing")
s = s.replace(old, new, 1)

old = '''            item = inst_by_id[self._selected_global_id(value)]
            channel_zones[ch] = [
                MelodicInstrumentZone(
                    instrument=item,
                    key_low=0,
                    key_high=127,
                    midi_pitch=item.midi_pitch,
                )
            ]
'''
new = '''            gid = self._selected_global_id(value)
            if self._is_retail_drum_melodic_value(value):
                item = self._drum_as_melodic_instrument(drum_by_id[gid])
            else:
                item = inst_by_id[gid]
            channel_zones[ch] = [
                MelodicInstrumentZone(
                    instrument=item,
                    key_low=0,
                    key_high=127,
                    midi_pitch=item.midi_pitch,
                )
            ]
'''
if old not in s:
    raise SystemExit("gui: build channel zone marker missing")
s = s.replace(old, new, 1)

p.write_text(s, encoding="utf-8")

print("Applied: CC7+CC11 automation + percussion in melodic list + v1.0.12")
