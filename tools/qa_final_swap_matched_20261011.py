"""Read-only workload-matched A/B/A for swap frequency. No settings changes."""
from pathlib import Path
import csv,statistics,json
from collections import defaultdict
R=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tests\swap_decouple_final_20261011")
P=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf")
names=["decoupled_A","present_every_frame","decoupled_B"]
grouped={}
for name in names:
    j=R/(name+".json")
    if not j.exists():print("PENDING",name);continue
    meta=json.loads(j.read_text("utf8"))
    groups=defaultdict(list)
    path=P/meta["session"]/"frame_times.csv"
    with path.open(encoding="utf8",errors="replace",newline="") as f:
        for r in csv.DictReader(f):
            if any(r.get(k)!=v for k,v in [
                ("level_id","13"),("game_mode1","4194304"),
                ("bool_demo_mode","1"),("loading_stage","-1")]):continue
            draws=float(r["draw_calls"]);tri=float(r["triangles"])
            bucket=(int(draws)//40,int(tri)//800)
            groups[bucket].append({
                "total":float(r["total_ms"]),
                "swap":float(r["swap_window_ms"]),
                "geo":float(r["mainframe_level_geometry_ms"]),
                "models":float(r["mainframe_execute_instances_ms"]),
                "submit":float(r["render_submit_ms"]),
                "draws":draws,"tri":tri,
            })
    grouped[name]=groups
if len(grouped)==3:
    common=set.intersection(*(set(grouped[name].keys()) for name in names))
    common=[i for i in common if min(len(grouped[n][i]) for n in names)>=12]
    weights={i:min(len(grouped[n][i]) for n in names) for i in common}
    totalW=sum(weights.values())
    print("COMMON_BINS",len(common),"MATCHED_FRAMES_PER_MODE",totalW)
    if not totalW:raise RuntimeError("Not enough workload overlap")
    def avg_field(name,field):
        return sum(weights[k]*statistics.fmean(r[field] for r in grouped[name][k])
                   for k in common)/totalW
    def rate_over(name,field,thr):
        return sum(weights[k]*statistics.fmean(float(r[field]>thr) for r in grouped[name][k])
                   for k in common)/totalW
    lines=[]
    for name in names:
        vals={"name":name,"matched_samples":totalW}
        for field in ("total","swap","geo","models","submit","draws","tri"):
            vals[field]=round(avg_field(name,field),4)
        vals["slow_fraction"] = round(rate_over(name,"total",5),4)
        vals["swap_gt2_fraction"] = round(rate_over(name,"swap",2),4)
        print(json.dumps(vals))
        lines.append(vals)
    (R/"MATCHED_COMPARISON.json").write_text(json.dumps(lines,indent=2),encoding="utf8")
