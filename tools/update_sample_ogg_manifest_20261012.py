from pathlib import Path
folder=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods\music\example_named_ogg_pack")
ini=folder/"music.ini"
s=ini.read_text(encoding="utf-8")
required={
 "main_menu":"Lego Racers 2 - Menu Extended by AI.ogg",
 "credits":"SM64 Powerful Mario (CTR INST).ogg",
 "boss_races":"CTR - Battle Music [ReMake By CarisaDemon].ogg",
}
for key,file in required.items():
 if not (folder/file).is_file(): raise RuntimeError("Missing song "+file)
 if "\n"+key+" =" in s: raise RuntimeError("Existing "+key)
lines="".join(f"{key} = {file}\n" for key,file in required.items())
# Insert inside [levels], not [songs].
s=s.replace("\n[songs]\n","\n; Special original CTR music cues.\n"+lines+"\n[songs]\n",1)
s+="\n[custom_tracks]\n; Example, UNCOMMENT ONLY for a matching installed custom track:\n"
s+="; assembly_lane = CTRNF - Drive-Thru Danger [ReMake By CarisaDemon].ogg\n"
s+="; The ID must match [forge_mod] id in the custom track's track.ini.\n"
s+="; If that track is missing, the link is invisible and silent.\n"
ini.write_text(s,encoding="utf-8")
readme=folder/"README.txt"
with readme.open("a",encoding="utf-8") as f:
 f.write("\nASSOCIATIONS IN music.ini:\n")
 for key,file in required.items(): f.write(f"  {key} -> {file}\n")
 f.write("  [custom_tracks] <track_web_id> = <song filename>\n")
 f.write("  A custom-only song is hidden when its custom track is not installed.\n")
print("MANIFEST_UPDATED",len(required),"special slots")
