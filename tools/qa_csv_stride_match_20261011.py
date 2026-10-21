"""Read-only matched-workload analysis of CSV stride A/B/A. Use bins of draw
calls and triangle count to separate scene differences from instrumentation.
"""
from pathlib import Path
import csv,json,statistics,collections
R=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tests\csv_stride_20261011")
P=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf")
names=("baseline_a","sparse_10","baseline_b")
samples={}
for name in names:
    meta=json.loads((R/(name+".json")).read_text(encoding="utf-8"))
    rows=[]
    with (P/meta["session"]/"frame_times.csv").open(encoding="utf8",errors="replace",newline="") as f:
        for line in csv.DictReader(f):
            if not all(line.get(k)==v for k,v in
                (("level_id","13"),("game_mode1","4194304"),
                 ("bool_demo_mode","1"),("loading_stage","-1"))):
                continue
            line={k:float(v) for k,v in line.items() if k.endswith("_ms") or k=="gpu_frame_ms_latest" or k in
                ("draw_calls","triangles")}
            row={"signature":(int(line["draw_calls"])//50,int(line["triangles"])//1000)}
            row.update(line)
            rows.append(row)
    samples[name]=rows
    print("SCENE",name,"MEASURED_CSV",len(rows))
def grouped(rows):
    groups=collections.defaultdict(list)
    for r in rows:groups[r["signature"]].append(r)
    return groups
sets={name:grouped(rows) for name,rows in samples.items()}
valid=[sig for sig in set.intersection(*(set(sets[n]) for n in names))
    if all(len(sets[n][sig])>=4 for n in names)]
print("COMMON_MATCHED_BINS",len(valid))
fields=["total_ms","mainframe_level_geometry_ms",
        "mainframe_execute_instances_ms","render_submit_ms",
        "mainframe_effects_ms","draw_otag_parse_ms",
        "swap_window_ms","gpu_frame_ms_latest",
        "draw_calls","triangles"]
def matched(name,field):
    return sum(
       statistics.fmean(r[field] for r in sets[name][sig]) *
       min(len(sets[n][sig]) for n in names)
       for sig in valid)/sum(min(len(sets[n][sig]) for n in names) for sig in valid)
for f in fields:
    print(f,*[(name,round(matched(name,f),4)) for name in names])
for sig in sorted(valid,key=lambda s:-min(len(sets[n][s]) for n in names))[:14]:
    count=min(len(sets[n][sig]) for n in names)
    print("BIN",sig,"matched",count,
       "work",*[round(statistics.fmean(r["total_ms"] for r in sets[name][sig]),3) for name in names])

