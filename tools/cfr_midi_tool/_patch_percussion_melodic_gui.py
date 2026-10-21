from pathlib import Path
p=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools\cfr_midi_tool\gui.py")
s=p.read_text(encoding="utf-8")

if 'APP_VERSION = "1.0.11"' not in s:
    raise SystemExit("expected v1.0.11")
s=s.replace('APP_VERSION = "1.0.11"','APP_VERSION = "1.0.12"',1)

old="from instrument_map import load_retail_catalog"
new="from instrument_map import RetailInstrument, RetailDrum, load_retail_catalog"
if old not in s: raise SystemExit("instrument_map import missing")
s=s.replace(old,new,1)

old='''        retail = [
            f"{x.global_id:03d} | {self.catalog.instrument_display(x.global_id)} | "
            f"GM {x.midi_program if x.midi_program >= 0 else '-'} | "
            f"transpose {x.midi_pitch:+d} | SPU {x.spu_index:03d}"
            for x in self.catalog.instruments
        ]
        return ["(None / Unassigned)"] + retail + self._sf2_option_values()
'''
new='''        retail = [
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
if old not in s: raise SystemExit("instrument options block missing")
s=s.replace(old,new,1)

old='''    @staticmethod
    def _selected_global_id(value: str) -> int:
        if App._is_unassigned(value):
            raise ValueError("the mapping is unassigned")
        return int(value.split("|", 1)[0].strip())

'''
new='''    @staticmethod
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
        # Short/drum metadata has no ADSR pair, so use the same safe envelope
        # used for imported melodic SF2 samples. Keep the real retail sample,
        # volume and drum playback pitch.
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
if old not in s: raise SystemExit("selected id block missing")
s=s.replace(old,new,1)

old='''            gid = self._selected_global_id(value)
            item = next(x for x in self.catalog.instruments if x.global_id == gid)
            play_sample_preview(
                item.spu_index,
                ctr_note_pitch(item.base_pitch, midi_note - item.midi_pitch),
            )
'''
new='''            gid = self._selected_global_id(value)
            if self._is_retail_drum_melodic_value(value):
                drum = next(
                    x for x in self.catalog.drums
                    if x.global_id == gid
                )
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
if old not in s: raise SystemExit("preview instrument block missing")
s=s.replace(old,new,1)

old='''            channel_map[ch] = inst_by_id[self._selected_global_id(value)]
'''
new='''            gid = self._selected_global_id(value)
            if self._is_retail_drum_melodic_value(value):
                channel_map[ch] = self._drum_as_melodic_instrument(
                    drum_by_id[gid]
                )
            else:
                channel_map[ch] = inst_by_id[gid]
'''
if old not in s: raise SystemExit("preview map block missing")
s=s.replace(old,new,1)

old='''            item = inst_by_id[self._selected_global_id(value)]
            channel_zones[ch] = [
                MelodicInstrumentZone(
                    instrument=item,
                    key_low=0,
                    key_high=127,
                    midi_pitch=item.midi_pitch,
                )
            ]
'''
new='''            gid = self._selected_global_id(value)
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
if old not in s: raise SystemExit("build zone block missing")
s=s.replace(old,new,1)

p.write_text(s,encoding="utf-8")
print("gui percussion-in-melodic + v1.0.12 patched")
