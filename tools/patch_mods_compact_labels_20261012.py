from pathlib import Path
p=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\game\230\MM_Mods.c")
s=p.read_text(encoding="utf-8")
changes=[
 ('"SELECT A CATEGORY"', '"SELECT CATEGORY"'),
 ('"ADD MODS TO ASSETS/MODS/RACERS"', '"ADD CHARACTER MOD"'),
 ('"ADD KART.INI TO ASSETS/MODS/KARTS"', '"ADD KART.INI PACK"'),
 ('"ADD A WHEELS.INI PACK"', '"ADD WHEELS.INI"'),
 ('"CROSS: TOGGLE | PAGE %d/%d"', '"TOGGLE  PAGE %d/%d"'),
 ('"CROSS: TOGGLE   PAGE %d/%d"', '"TOGGLE  PAGE %d/%d"'),
 ('"%d COLORS | PAGE %d/%d"', '"%d COLORS  %d/%d"'),
 ('"%s | MODULAR BODY | PAGE %d/%d"', '"BODY %s %d/%d"'),
 ('"REFRESH MODS / OFFSETS"', '"REFRESH ALL MODS"'),
 ('"RELOADS ALL MOD PACKS"', '"RELOAD ALL PACKS"'),
 ('"UPDATES TRACK AND MUSIC LISTS"', '"TRACKS + MUSIC"'),
 ('"ADD TRACK.INI TO MODS"', '"ADD TRACK PACK"'),
 ('"ADD MUSIC.INI TO MODS"', '"ADD MUSIC PACK"'),
]
for old,new in changes:
 if old not in s: raise RuntimeError("Missing "+old)
 s=s.replace(old,new)
old='''        43,
        NATIVE_MODS_CONTENT_W,
        21
    };'''
new='''        60,
        NATIVE_MODS_CONTENT_W,
        21
    };'''
if s.count(old)!=1: raise RuntimeError("General button position mismatch")
s=s.replace(old,new,1)
if 'NATIVE_MODS_PANEL_CENTER_X + offsetX, 48,' not in s:
 raise RuntimeError("General text position anchor missing")
s=s.replace('NATIVE_MODS_PANEL_CENTER_X + offsetX, 48,',
            'NATIVE_MODS_PANEL_CENTER_X + offsetX, 65,',1)
s=s.replace('NATIVE_MODS_PANEL_CENTER_X + offsetX, 88,',
            'NATIVE_MODS_PANEL_CENTER_X + offsetX, 108,',1)
s=s.replace('NATIVE_MODS_PANEL_CENTER_X + offsetX, 112,',
            'NATIVE_MODS_PANEL_CENTER_X + offsetX, 130,',1)
p.write_text(s,encoding="utf-8")
print("COMPACT_LABELS_READY",len(changes))
