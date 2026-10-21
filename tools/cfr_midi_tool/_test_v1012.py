from midi_reader import MidiFile, MidiEvent
from cseq_encoder import build_melodic_sequence, MelodicInstrumentZone, build_project_with_zones
from validator import validate_midi
from song_preview import _channel_volume_automation
from instrument_map import load_retail_catalog
from gui import App

events=[
    MidiEvent(0,0,0,"volume",channel=0,a=7,b=100),
    MidiEvent(0,0,1,"note_on",channel=0,a=60,b=100),
    MidiEvent(120,0,2,"expression",channel=0,a=11,b=64),
    MidiEvent(240,0,3,"expression",channel=0,a=11,b=127),
    MidiEvent(360,0,4,"note_off",channel=0,a=60,b=0),
    MidiEvent(360,0,5,"end_of_track",meta_type=0x2f),
]
m=MidiFile(0,480,1,events,[])
seq=build_melodic_sequence(m,0,{0:0},0,{0:0})
print("seq_hex",seq.payload.hex())
assert b"\x06\xc8" in seq.payload, seq.payload.hex()
assert b"\x06\x64" in seq.payload, seq.payload.hex()
assert not any(i.code=="EXPRESSION_NOT_ENCODED" for i in validate_midi(m).issues)
curve=_channel_volume_automation(m)[0]
print("curve",curve)
assert curve[0][1] < 1.0 and any(abs(g-((100*64)/(127*127)))<1e-9 for _,g in curve)

catalog=load_retail_catalog()
drum=catalog.drums[0]
inst=App._drum_as_melodic_instrument(drum)
print("drum_as_melodic",drum.global_id,drum.spu_index,inst.base_pitch,inst.ad,inst.sr)
zone=MelodicInstrumentZone(inst,0,127,0)
pack=build_project_with_zones(m,{0:[zone]}, {})
print("pack_bytes",len(pack))
assert len(pack)>32

class Dummy:
    catalog=catalog
    def _sf2_option_values(self): return []
opts=App._instrument_options(Dummy())
drum_opts=[x for x in opts if x.startswith("DRUM ")]
print("melodic_options",len(opts),"percussion_entries",len(drum_opts))
assert len(drum_opts)==len(catalog.drums)
print("OK")
