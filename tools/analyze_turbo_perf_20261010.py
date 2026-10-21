"""Read Crash Forge per-frame profiler CSV without starting the game.
Usage: python tools/analyze_turbo_perf_20261010.py [frame_times.csv]
No changes to source, binaries, settings or user desktop.
"""
from pathlib import Path
import csv, sys, statistics, collections
root=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf")
files=sorted(root.glob("*/frame_times.csv"), key=lambda p:p.stat().st_mtime,reverse=True)
path=Path(sys.argv[1]) if len(sys.argv)>1 else files[0]
def pct(seq,p):
    if not seq:return 0.
    s=sorted(seq);i=(len(s)-1)*p;lo=int(i);frac=i-lo
    return s[lo]*(1-frac)+s[min(len(s)-1,lo+1)]*frac
def f(row,key):
    try:return float(row.get(key,0) or 0)
    except(ValueError,TypeError):return 0.
rows=list(csv.DictReader(path.open("r",encoding="utf-8-sig",newline="")))
print("SESSION",path.parent.name,"frames",len(rows))
print("ALL levels:",collections.Counter(r.get("level_id") for r in rows))
# Keep actual world rendering and isolate each level; menu ID=41 in these builds.
sections=collections.defaultdict(list)
for r in rows:
    if f(r,"draw_calls")<30 or f(r,"num_plyr")!=1:continue
    sections[r.get("level_id","?")].append(r)
print("WORLD rendering by level:")
fields=("work_ms","mainframe_level_geometry_ms","mainframe_execute_instances_ms","draw_otag_parse_ms","render_submit_ms","gpu_frame_ms_latest","draw_calls","triangles")
for k,g in sorted(sections.items(),key=lambda x:len(x[1]),reverse=True):
    if len(g)<50:continue
    print("LEVEL",k,"n",len(g),"fps_by_mean",round(1000/statistics.mean(f(r,"work_ms") for r in g),1))
    for key in fields:
        data=[f(r,key) for r in g]
        print("  %-32s avg=%7.3f p50=%7.3f p95=%7.3f p99=%7.3f max=%8.2f"%(key,statistics.mean(data),pct(data,.5),pct(data,.95),pct(data,.99),max(data)))
    good=sum(f(r,"work_ms")<=5.0 for r in g)
    print("  UNDER_5MS %d/%d (%.1f%%)"%(good,len(g),100*good/len(g)))
    slow=[r for r in g if f(r,"work_ms")>5]
    if slow:
        print("  >5ms HOT dominant:",collections.Counter(x["dominant_bucket"] for x in slow).most_common(9))
        print("  TOP 5 spikes:",[(r["frame_index"],r["work_ms"],r["dominant_bucket"]) for r in sorted(slow,key=lambda r:f(r,"work_ms"),reverse=True)[:5]])
