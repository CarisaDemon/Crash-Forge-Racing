from pathlib import Path
from collections import defaultdict,Counter
from statistics import mean
import csv,io
base=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf")
sessions=sorted((p for p in base.iterdir() if p.is_dir()),key=lambda p:p.name,reverse=True)[:100]
printed=0
for d in sessions:
    f=d/"frame_times.csv"
    if not f.is_file(): continue
    try:
        with f.open("rb") as h:
            head=h.readline().decode(errors="replace").strip()
            if "target_fps" not in head:continue
            length=h.seek(0,2)
            h.seek(max(0,length-310000))
            if length>310000:h.readline()
            raw=h.read().decode(errors="replace")
            raw=raw.rsplit("\n",1)[0]
            sample=list(csv.DictReader(io.StringIO(head+"\n"+raw)))
            if not sample:continue
            modes=Counter((r.get("level_id"),r.get("game_mode1"),r.get("target_fps"),
                   r.get("num_plyr")) for r in sample)
            signature,count=modes.most_common(1)[0]
            if signature[0] not in ("3","12","13","14","39","41") and count<300:continue
            work=[float(r["work_ms"]) for r in sample if r.get("work_ms","").replace(".","",1).isdigit()]
            if not work:continue
            print(d.name,"bytes",length,"primary",signature,"records",count,"samples",len(sample),
                  "work_fps",round(1000/mean(work),1))
            printed+=1
    except (OSError,KeyError,ValueError):continue
print("MATCHED_SESSIONS",printed)
