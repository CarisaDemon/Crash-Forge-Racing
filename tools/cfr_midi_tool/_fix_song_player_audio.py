from pathlib import Path

p = Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools\cfr_midi_tool\song_preview.py")
s = p.read_text(encoding="utf-8")

if "import time\n" not in s:
    s = s.replace("import tempfile\nimport wave\n", "import tempfile\nimport time\nimport wave\n", 1)

start = s.index('_MCI_ALIAS = "cfr_song_preview"\n')
end = s.index('# Exact 108-entry retail table', start)

new = r'''_last_render_path: Path | None = None

# The old song transport used WinMM/MCI. On some Windows audio setups MCI
# reports "playing" but produces no audible output, while winsound works
# normally (the tool's Audition buttons already prove that path works).
#
# Keep the public transport API unchanged, but use winsound for playback and
# track pause/seek position ourselves.
_transport_path: Path | None = None
_transport_mode = "closed"
_transport_length_ms = 0
_transport_position_ms = 0
_transport_play_start_ms = 0
_transport_started_at = 0.0
_transport_segment_path: Path | None = None


def _wav_length_ms(path: Path) -> int:
    with wave.open(str(path), "rb") as wav:
        rate = max(1, int(wav.getframerate()))
        return max(0, int(round(wav.getnframes() * 1000.0 / rate)))


def _cleanup_transport_segment() -> None:
    global _transport_segment_path
    p = _transport_segment_path
    _transport_segment_path = None
    if p is not None:
        try:
            p.unlink(missing_ok=True)
        except OSError:
            pass


def _render_transport_segment(path: Path, start_ms: int) -> Path:
    """Create a WAV beginning at start_ms so winsound can support seeking."""
    global _transport_segment_path

    _cleanup_transport_segment()

    with wave.open(str(path), "rb") as source:
        rate = max(1, int(source.getframerate()))
        start_frame = max(
            0,
            min(
                source.getnframes(),
                int(round(max(0, start_ms) * rate / 1000.0)),
            ),
        )
        source.setpos(start_frame)

        temp = tempfile.NamedTemporaryFile(
            prefix="cfr_song_transport_",
            suffix=".wav",
            delete=False,
        )
        out = Path(temp.name)
        temp.close()

        with wave.open(str(out), "wb") as target:
            target.setparams(source.getparams())
            while True:
                chunk = source.readframes(65536)
                if not chunk:
                    break
                target.writeframes(chunk)

    _transport_segment_path = out
    return out


def close_song_preview() -> None:
    global _transport_path
    global _transport_mode
    global _transport_length_ms
    global _transport_position_ms
    global _transport_play_start_ms
    global _transport_started_at

    if winsound is not None:
        try:
            winsound.PlaySound(None, 0)
        except Exception:
            pass

    _cleanup_transport_segment()
    _transport_path = None
    _transport_mode = "closed"
    _transport_length_ms = 0
    _transport_position_ms = 0
    _transport_play_start_ms = 0
    _transport_started_at = 0.0


def open_song_preview(path: str | Path) -> Path:
    global _transport_path
    global _transport_mode
    global _transport_length_ms
    global _transport_position_ms
    global _transport_play_start_ms
    global _transport_started_at

    p = Path(path).resolve()
    if not p.is_file():
        raise FileNotFoundError(p)

    if winsound is None:
        raise RuntimeError("Preview transport currently requires Windows")

    try:
        winsound.PlaySound(None, 0)
    except Exception:
        pass
    _cleanup_transport_segment()

    _transport_path = p
    _transport_length_ms = _wav_length_ms(p)
    _transport_mode = "stopped"
    _transport_position_ms = 0
    _transport_play_start_ms = 0
    _transport_started_at = 0.0
    return p


def _transport_current_position() -> int:
    global _transport_mode
    global _transport_position_ms

    if _transport_mode != "playing":
        return max(0, min(_transport_length_ms, _transport_position_ms))

    elapsed = max(0, int(round((time.monotonic() - _transport_started_at) * 1000.0)))
    pos = max(0, _transport_play_start_ms + elapsed)

    if _transport_length_ms > 0 and pos >= _transport_length_ms:
        _transport_position_ms = _transport_length_ms
        _transport_mode = "stopped"
        _cleanup_transport_segment()
        return _transport_length_ms

    _transport_position_ms = pos
    return pos


def play_rendered_preview(
    path: str | Path | None = None,
    start_ms: int | None = None,
) -> None:
    global _transport_mode
    global _transport_position_ms
    global _transport_play_start_ms
    global _transport_started_at

    if winsound is None:
        raise RuntimeError("Preview transport currently requires Windows")

    if path is not None:
        p = Path(path).resolve()
        if _transport_path != p or _transport_mode == "closed":
            open_song_preview(p)

    if _transport_path is None:
        raise RuntimeError("Render a song preview first")

    if start_ms is None:
        if _transport_mode == "paused":
            start_ms = _transport_current_position()
        else:
            start_ms = 0

    start = max(0, int(start_ms))
    if _transport_length_ms > 0:
        if start >= _transport_length_ms:
            start = 0
        else:
            start = min(start, _transport_length_ms - 1)

    winsound.PlaySound(None, 0)

    if start <= 0:
        _cleanup_transport_segment()
        source = _transport_path
    else:
        source = _render_transport_segment(_transport_path, start)

    winsound.PlaySound(
        str(source),
        winsound.SND_FILENAME
        | winsound.SND_ASYNC
        | winsound.SND_NODEFAULT,
    )

    _transport_mode = "playing"
    _transport_position_ms = start
    _transport_play_start_ms = start
    _transport_started_at = time.monotonic()


def pause_song_preview() -> None:
    global _transport_mode
    global _transport_position_ms
    global _transport_started_at

    if _transport_path is None or winsound is None:
        return

    if _transport_mode == "playing":
        position = _transport_current_position()
        winsound.PlaySound(None, 0)
        _transport_position_ms = position
        _transport_started_at = 0.0
        _transport_mode = "paused"


def stop_song_preview() -> None:
    global _transport_mode
    global _transport_position_ms
    global _transport_play_start_ms
    global _transport_started_at

    if winsound is not None:
        try:
            winsound.PlaySound(None, 0)
        except Exception:
            pass

    _cleanup_transport_segment()
    if _transport_path is None:
        _transport_mode = "closed"
    else:
        _transport_mode = "stopped"
    _transport_position_ms = 0
    _transport_play_start_ms = 0
    _transport_started_at = 0.0


def song_preview_state() -> tuple[str, int, int]:
    if _transport_path is None:
        return "closed", 0, 0

    pos = _transport_current_position()
    return _transport_mode, int(pos), int(_transport_length_ms)


'''

s = s[:start] + new + s[end:]
p.write_text(s, encoding="utf-8")

g = Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools\cfr_midi_tool\gui.py")
gs = g.read_text(encoding="utf-8")
gs = gs.replace('APP_VERSION = "1.0.10"', 'APP_VERSION = "1.0.11"', 1)
g.write_text(gs, encoding="utf-8")

print("winsound song transport + v1.0.11 applied")
