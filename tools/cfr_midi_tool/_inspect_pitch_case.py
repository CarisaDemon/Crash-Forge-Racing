from pathlib import Path
from midi_reader import read_midi
from cseq_format import parse_pack
from instrument_map import load_retail_catalog

midi_path = Path(r"C:\Users\pchabitacion\Music\CTR - Desert Palace.mid")
cseq_path = Path(r"C:\Crash Team Racing\Crash Team Racing CSEQ Liberation Test\assets\mods\music\ctr_-_desert_palace\track.cseq")

m = read_midi(midi_path)
print("MIDI")
channels = sorted({e.channel for e in m.events if e.channel is not None and e.kind in ("note_on","note_off")})
for ch in channels:
    ns = [int(e.a) for e in m.events if e.channel == ch and e.kind == "note_on" and e.a is not None]
    ps = sorted({int(e.a) for e in m.events if e.channel == ch and e.kind == "program_change" and e.a is not None})
    print(ch + 1, "prog", ps, "range", (min(ns), max(ns)) if ns else None, "first", ns[:12])

p = parse_pack(cseq_path.read_bytes())
print("CSEQ inst", [(x.index, x.base_pitch, x.spu_index) for x in p.instruments])
print("CSEQ drums", [(x.index, x.pitch, x.spu_index) for x in p.drums])
for s in p.songs[0].sequences:
    ons = [e.args[0] for e in s.events if e.opcode == 5 and e.args]
    inst = [e.args[0] for e in s.events if e.opcode == 9 and e.args]
    print("seq", s.index, "flags", s.flags, "unk", s.unknown, "inst", inst[:5], "range", (min(ons), max(ons)) if ons else None, "first", ons[:12])

c = load_retail_catalog()
print("CATALOG MATCH")
for x in p.instruments:
    matches = [i for i in c.instruments if i.spu_index == x.spu_index and i.base_pitch == x.base_pitch]
    print(x.index, [(m.global_id, c.instrument_display(m.global_id), m.midi_program, m.midi_pitch) for m in matches[:8]])
