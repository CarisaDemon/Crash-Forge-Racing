from pathlib import Path
from midi_reader import read_midi
from cseq_format import parse_pack
from instrument_map import load_retail_catalog
from song_preview import ctr_note_pitch

midi = read_midi(r"C:\Users\pchabitacion\Music\CTR - Desert Palace.mid")
pack = parse_pack(Path(r"C:\Crash Team Racing\Crash Team Racing CSEQ Liberation Test\assets\mods\music\ctr_-_desert_palace\track.cseq").read_bytes())
catalog = load_retail_catalog()

# Resolve each CSEQ instrument back to its retail catalog entry.
resolved = []
for inst in pack.instruments:
    hits = [x for x in catalog.instruments if x.spu_index == inst.spu_index and x.base_pitch == inst.base_pitch]
    resolved.append(hits[0] if hits else None)

print("Resolved:", [(x.global_id, x.midi_pitch, catalog.instrument_display(x.global_id)) if x else None for x in resolved])

melodic_channels = [ch for ch in sorted({e.channel for e in midi.events if e.kind == "note_on" and e.channel is not None}) if ch != 9]
melodic_seqs = [s for s in pack.songs[0].sequences if not (s.flags & 1)]
ok = True
for ch, seq in zip(melodic_channels, melodic_seqs):
    midi_notes = [int(e.a) for e in midi.events if e.channel == ch and e.kind == "note_on" and e.a is not None]
    inst_id = 0
    cseq_notes = []
    inst_ids = []
    for ev in seq.events:
        if ev.opcode == 9:
            inst_id = ev.args[0]
        elif ev.opcode == 5:
            cseq_notes.append(ev.args[0])
            inst_ids.append(inst_id)
    if len(midi_notes) != len(cseq_notes):
        print("count mismatch", ch, len(midi_notes), len(cseq_notes)); ok=False; continue
    for i,(mn,cn,ii) in enumerate(zip(midi_notes,cseq_notes,inst_ids)):
        meta = resolved[ii]
        expected = mn - (meta.midi_pitch if meta else 0)
        if cn != expected:
            print("note mismatch",ch,i,mn,cn,expected,ii); ok=False; break
        if meta:
            a=ctr_note_pitch(meta.base_pitch, cn)
            b=ctr_note_pitch(meta.base_pitch, mn-meta.midi_pitch)
            if a != b:
                print("pitch mismatch",ch,i,a,b); ok=False; break
    print("ch",ch+1,"notes",len(midi_notes),"OK" if ok else "CHECK")
print("PARITY", "OK" if ok else "FAILED")
