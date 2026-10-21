"""Read small bounded samples throughout a large *live* frame CSV without touching game.
Do not read entire continually growing 350MB profiler file. No interaction with CTR.
"""
from pathlib import Path
from collections import defaultdict,Counter
from statistics import mean,median
import csv,io,math,os
GAME=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music")
SESS=GAME/"debug"/"perf"/"2026-10-11_21-14-41_v2.0.8"
CSV=SESS/"frame_times.csv"
N=44
CHUNK=540000
COLUMNS=["work_ms","total_ms","mainframe_level_geometry_ms","level_sky_ms",
"level_draw_ovr_ms","mainframe_execute_instances_ms",
"render_submit_ms","draw_otag_parse_ms","mainframe_effects_ms",
"swap_window_ms","gpu_frame_ms_latest","draw_calls","triangles","shader_switches"]
def read():
    with CSV.open("rb") as f:
        header=f.readline().decode(errors="replace").strip()
        end=f.seek(0,2)
        sample=[]
        for j in range(N):
            start=max(0,int((end-CHUNK)*j/(N-1)))
            f.seek(start)
            if start>0:f.readline()
            raw=f.read(CHUNK).decode("utf8",errors="replace")
            if "\n" not in raw: continue
            raw=raw.rsplit("\n",1)[0]
            rows=csv.DictReader(io.StringIO(header+"\n"+raw))
            sample.extend(r for r in rows if r.get("frame_index","").isdigit())
        return end,sample
def pct(v,q):
    sv=sorted(v)
    return sv[int((len(sv)-1)*q)]
def summary(rr,key):
    fields={}
    for col in COLUMNS:
        try:
            vals=[float(r[col]) for r in rr]
            fields[col]=(round(mean(vals),3),round(pct(vals,.95),3),round(pct(vals,.99),3))
        except (KeyError,TypeError,ValueError):pass
    total=[float(r["work_ms"]) for r in rr]
    ms5=sum(x>5 for x in total)
    print("MODE",key,"SAMPLES",len(rr),"WORK_FPS",round(1000/mean(total),1),
          "FRAME_OVER_5MS",ms5,"PERCENT",round(ms5/len(rr)*100,2))
    for col,tuple3 in fields.items():
        print(" ",col,"avg_p95_p99_ms",tuple3)
    return fields
length,allrows=read()
print("FILE_LENGTH",length,"ROWS_SAMPLED",len(allrows),"LAST_ROW_IDX",allrows[-1].get("frame_index"))
groups=defaultdict(list)
for row in allrows:
    try:
        groups[(int(row["level_id"]),int(row["game_mode1"]),
                int(row["loading_stage"]),int(row["bool_demo_mode"]),
                int(row["num_plyr"]))].append(row)
    except ValueError: pass
for key,rr in sorted(groups.items(),key=lambda it:len(it[1]),reverse=True)[:20]:
    if len(rr)>=200:
        summary(rr,key)
bylvl=defaultdict(list)
for key,rr in groups.items():
    if key[2]<0 and key[0] not in (39,41):
        bylvl[key[0]].extend(rr)
print("GAME_LEVELS",sorted(((k,len(v)) for k,v in bylvl.items()),key=lambda a:-a[1]))
for lv,rr in sorted(bylvl.items(),key=lambda a:-len(a[1]))[:7]:
    if len(rr)>=250:
        summary(rr,("COMBINED_LEVEL",lv))
