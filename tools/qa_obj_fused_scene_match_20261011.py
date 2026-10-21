"""Scene-matched draw/triangle workload comparison for the OBJ-B3 A/B/A QA.
Not deterministic frame parity; this statistical adjustment is only a check.
"""
from pathlib import Path
import json,csv,statistics,collections
R=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tests\obj_fused_20261011")
P=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf")
names=["original_A","fused_B3","original_A2"]
data={}
cols=["total_ms","mainframe_level_geometry_ms","mainframe_execute_instances_ms",
      "render_submit_ms","draw_otag_parse_ms","mainframe_effects_ms",
      "swap_window_ms","gpu_frame_ms_latest","draw_calls","triangles"]
for n in names:
    meta=json.loads((R/(n+".json")).read_text(encoding="utf8"))
    entries=[]
    with (P/meta["perf_session"]/"frame_times.csv").open(newline="",encoding="utf8",errors="replace") as f:
        for x in csv.DictReader(f):
            if (x["level_id"],x["game_mode1"],x["bool_demo_mode"],x["loading_stage"])!=("13","4194304","1","-1"):continue
            y={k:float(x[k]) for k in cols}
            y["bin"]=(int(y["draw_calls"])//50,int(y["triangles"])//1000)
            entries.append(y)
    data[n]=entries
    print(n,"frames",len(entries))
groups={n:collections.defaultdict(list) for n in names}
for n in names:
    for x in data[n]:groups[n][x["bin"]].append(x)
shared=set(groups[names[0]])&set(groups[names[1]])&set(groups[names[2]])
bins=[b for b in shared if min(len(groups[n][b]) for n in names)>=4]
assert bins
weights={b:min(len(groups[n][b]) for n in names) for b in bins}
w=sum(weights.values())
out=["COMMON_BINS="+str(len(bins)),"MATCHED_WEIGHT="+str(w)]
for k in cols:
    values=[sum(weights[b]*statistics.fmean(x[k] for x in groups[n][b])
             for b in bins)/w for n in names]
    out.append(k+"  "+' '.join(f"{n}={v:.5f}" for n,v in zip(names,values)))
    print(out[-1])
(R/"scene_matched.txt").write_text("\n".join(out)+"\n",encoding="utf8")
