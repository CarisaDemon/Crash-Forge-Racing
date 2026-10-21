from pathlib import Path
from collections import defaultdict
from statistics import fmean
import csv
base=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf")
runs={
 "BEFORE_1104":"2026-10-09_11-04-35_v2.0.8",
 "NEW_1120":"2026-10-09_11-20-18_v2.0.8",
}
col=["total_ms","mainframe_level_geometry_ms","level_draw_ovr_ms","mainframe_execute_instances_ms","mainframe_effects_ms","render_submit_ms","draw_otag_parse_ms","gpu_frame_ms_latest","triangles","draw_calls","gpu_splits"]
tracked={}
for name,run in runs.items():
    p=base/run/"frame_times.csv"
    selected=defaultdict(list)
    with p.open(encoding="utf-8",errors="replace",newline="",buffering=4*1024*1024) as f:
        dr=csv.DictReader(f)
        for line in dr:
            if (line["level_id"]!="13" or line["loading_stage"]!="-1" or line["bool_demo_mode"]!="0" or line["num_plyr"]!="1"): continue
            if line["game_mode1"] not in ("4194304","12582912"): continue
            selected[line["game_mode1"]].append(tuple(float(line[k]) for k in col))
    tracked[name]=selected
    for mode,rows in selected.items():
        n=len(rows)
        times=sorted(row[0] for row in rows)
        print("SUMMARY",name,mode,"frames",n,"fps",round(1000/fmean(times),1),"avg",round(fmean(times),4),
              "p95",round(times[int(.95*(n-1))],4),"p99",round(times[int(.99*(n-1))],4),
              "over5pct",round(100*sum(t>5 for t in times)/n,3),
              "tri",round(fmean(row[8] for row in rows),1),
              "drawcalls",round(fmean(row[9] for row in rows),1),flush=True)
for mode in ("4194304","12582912"):
    a=tracked["BEFORE_1104"][mode]; b=tracked["NEW_1120"][mode]
    aa=defaultdict(list);bb=defaultdict(list)
    for row in a:aa[(int(row[8]//250),int(row[9]//25))].append(row)
    for row in b:bb[(int(row[8]//250),int(row[9]//25))].append(row)
    overlap={key:min(len(aa[key]),len(bb[key])) for key in aa.keys()&bb.keys() if min(len(aa[key]),len(bb[key]))>=80}
    pairs=sum(overlap.values())
    print("MATCHED",mode,"bins",len(overlap),"pairs",pairs,"represent_pct_new",round(100*pairs/len(b),2))
    if pairs==0:continue
    for i,field in enumerate(col):
        before=sum(fmean(row[i] for row in aa[key])*weight for key,weight in overlap.items())/pairs
        new=sum(fmean(row[i] for row in bb[key])*weight for key,weight in overlap.items())/pairs
        print(field,"old",round(before,4),"new",round(new,4),"pct",round(100*(new/before-1),2) if before else 0)
print("DONE")
