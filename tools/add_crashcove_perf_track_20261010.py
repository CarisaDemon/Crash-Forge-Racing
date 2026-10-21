"""Internal 8-bot autorun test may target Crash Cove via a debug marker.
Game's normal menus/races remain unchanged, and its retail demo target stays.
"""
from pathlib import Path
import hashlib
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
f=root/"game"/"230"/"MM_Title.c"
raw=f.read_bytes()
nl="\r\n" if b"\r\n" in raw else "\n"
s=raw.decode("utf-8").replace("\r\n","\n")
old='''\t\t\t\tFILE *oxideMarker = fopen("debug/perf.oxide", "rb");
\t\t\t\tconst int useOxide = oxideMarker != NULL;
\t\t\t\tif (oxideMarker != NULL)
\t\t\t\t\tfclose(oxideMarker);

\t\t\t\tcutsceneLev = useOxide ? OXIDE_STATION : COCO_PARK;
\t\t\t\tPlatform_Log(
\t\t\t\t\t"[PERF TEST] launch track=%s custom_pool=%d all_bots=1 items=1\\n",
\t\t\t\t\tuseOxide ? "OXIDE_STATION" : "COCO_PARK",
\t\t\t\t\tmodCount);
'''
new='''\t\t\t\tFILE *oxideMarker = fopen("debug/perf.oxide", "rb");
\t\t\t\tFILE *crashMarker = fopen("debug/perf.crashcove", "rb");
\t\t\t\tconst int useOxide = oxideMarker != NULL;
\t\t\t\tconst int useCrashCove = (crashMarker != NULL) && !useOxide;
\t\t\t\tif (oxideMarker != NULL)
\t\t\t\t\tfclose(oxideMarker);
\t\t\t\tif (crashMarker != NULL)
\t\t\t\t\tfclose(crashMarker);

\t\t\t\t/* Internal unattended stress test ONLY. Crash Cove's skybox is
\t\t\t\t * needed to profile its expensive CPU vertex projection. */
\t\t\t\tcutsceneLev = useOxide ? OXIDE_STATION :
\t\t\t\t\t(useCrashCove ? CRASH_COVE : COCO_PARK);
\t\t\t\tPlatform_Log(
\t\t\t\t\t"[PERF TEST] launch track=%s custom_pool=%d all_bots=1 items=1\\n",
\t\t\t\t\tuseOxide ? "OXIDE_STATION" :
\t\t\t\t\t(useCrashCove ? "CRASH_COVE" : "COCO_PARK"),
\t\t\t\t\tmodCount);
'''
if s.count(old)!=1:raise RuntimeError("Source changed or already patched; no write")
if f.read_bytes()!=raw:raise RuntimeError("Concurrent write")
folder=root/"backups"/"crashcove_perf_autorun_20261010"
folder.mkdir(parents=True,exist_ok=True)
bak=folder/(f.name+".before_"+hashlib.sha256(raw).hexdigest()[:12]+".bak")
if not bak.exists():bak.write_bytes(raw)
f.write_bytes(s.replace(old,new,1).replace("\n",nl).encode("utf-8"))
print("BACKUP",bak)
print("PATCHED internal stress test accepts perf.crashcove; production unchanged")
