from pathlib import Path
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools\cfr_midi_tool")

p=root/"cseq_encoder.py"
s=p.read_text(encoding="utf-8")

needle='''def _u8_scaled(value_0_127: int) -> int:
    value_0_127 = max(0, min(127, int(value_0_127)))
    return min(255, value_0_127 * 2 + (1 if value_0_127 == 127 else 0))


'''
helper='''def _u8_scaled(value_0_127: int) -> int:
    value_0_127 = max(0, min(127, int(value_0_127)))
    return min(255, value_0_127 * 2 + (1 if value_0_127 == 127 else 0))


def _effective_volume_u8(channel_volume: int, expression: int) -> int:
    """Combine MIDI CC7 and CC11 into CTR's single sequence-volume value."""
    channel_volume = max(0, min(127, int(channel_volume)))
    expression = max(0, min(127, int(expression)))
    effective = (channel_volume * expression + 63) // 127
    return _u8_scaled(effective)


'''
if needle not in s: raise SystemExit("missing helper marker")
s=s.replace(needle,helper,1)

old='''        and e.kind in ("note_on", "note_off", "program_change", "volume", "pan")
'''
new='''        and e.kind in ("note_on", "note_off", "program_change", "volume", "expression", "pan")
'''
if old not in s: raise SystemExit("missing channel filter")
s=s.replace(old,new,1)

old_state='''    current_volume = 0xFF
    current_pan = 0x80
'''
new_state='''    current_channel_volume = 127
    current_expression = 127
    current_volume = _effective_volume_u8(
        current_channel_volume, current_expression
    )
    current_pan = 0x80
'''
if s.count(old_state)!=3: raise SystemExit(f"state blocks {s.count(old_state)}")
s=s.replace(old_state,new_state)

old='''        elif event.kind == "volume":
            current_volume = _u8_scaled(int(event.b or 0))
            out += _event(delta, 0x06, current_volume)
            last_tick = event.tick
        elif event.kind == "pan":
'''
new='''        elif event.kind == "volume":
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
if s.count(old)!=1: raise SystemExit(f"melodic volume block {s.count(old)}")
s=s.replace(old,new,1)

old='''        if event.kind == "volume":
            current_volume = _u8_scaled(int(event.b or 0))
            out += _event(delta, 0x06, current_volume)
            last_tick = event.tick
        elif event.kind == "pan":
'''
new='''        if event.kind == "volume":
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
if s.count(old)!=2: raise SystemExit(f"zoned/drum volume blocks {s.count(old)}")
s=s.replace(old,new)

old='''            if e.channel == channel and e.kind in ("note_on", "note_off", "volume", "pan")
'''
new='''            if e.channel == channel and e.kind in ("note_on", "note_off", "volume", "expression", "pan")
'''
if old not in s: raise SystemExit("missing drum filter")
s=s.replace(old,new,1)

p.write_text(s,encoding="utf-8")

p=root/"validator.py"
s=p.read_text(encoding="utf-8")
warning='''    if any(e.kind == "expression" for e in midi.events):
        issues.append(
            ValidationIssue(
                "warning",
                "EXPRESSION_NOT_ENCODED",
                "MIDI expression (CC11) is read, but the MVP encoder does not emit it yet.",
            )
        )

'''
if warning not in s: raise SystemExit("missing expression warning")
s=s.replace(warning,"",1)
p.write_text(s,encoding="utf-8")
print("encoder+validator CC7/CC11 patched")
