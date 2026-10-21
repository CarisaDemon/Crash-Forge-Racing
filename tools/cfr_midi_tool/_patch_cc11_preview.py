from pathlib import Path
import re
p=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools\cfr_midi_tool\song_preview.py")
s=p.read_text(encoding="utf-8")

old='''@dataclass(frozen=True)
class _Voice:
    start_seconds: float
'''
new='''@dataclass(frozen=True)
class _Voice:
    channel: int
    start_seconds: float
'''
if old not in s: raise SystemExit("voice marker missing")
s=s.replace(old,new,1)

s,n=re.subn(r'(_Voice\(\n)(\s+)(start_seconds=)',r'\1\2channel=ch,\n\2\3',s)
if n!=6: raise SystemExit(f"voice constructor count {n}")

marker='''def ctr_note_pitch(base_pitch: int, cseq_note: int) -> int:
'''
helper='''def _channel_volume_automation(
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
if marker not in s: raise SystemExit("pitch marker missing")
s=s.replace(marker,helper+marker,1)

old='''    total_frames = max(1, int(latest * OUTPUT_RATE))
    left = np.zeros(total_frames, dtype=np.float32)
    right = np.zeros(total_frames, dtype=np.float32)

    for voice, mono in prepared:
'''
new='''    total_frames = max(1, int(latest * OUTPUT_RATE))
    left = np.zeros(total_frames, dtype=np.float32)
    right = np.zeros(total_frames, dtype=np.float32)
    volume_automation = _channel_volume_automation(midi)

    for voice, mono in prepared:
'''
if old not in s: raise SystemExit("mix marker missing")
s=s.replace(old,new,1)

old='''        mono = mono[: end - start]

        amp = (
            (max(0, min(127, voice.velocity)) / 127.0)
            * (max(0, min(127, voice.volume)) / 127.0)
            * max(0.0, min(1.0, voice.sample_gain))
            * _GLOBAL_GAIN
        )
'''
new='''        mono = mono[: end - start]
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
if old not in s: raise SystemExit("amp marker missing")
s=s.replace(old,new,1)

p.write_text(s,encoding="utf-8")
print("preview CC7/CC11 automation patched")
