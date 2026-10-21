"""Summarize 5000-frame isolated real LEV sky experiments."""
from pathlib import Path
import csv, statistics
d=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010\debug\perf")
runs=[
("unmodified","2026-10-11_00-17-24_v2.0.8"),
("sector_dedup","2026-10-11_00-21-09_v2.0.8"),
("sector_and_vertex_cache","2026-10-11_00-22-42_v2.0.8")]
keys=("work_ms","mainframe_level_geometry_ms","level_sky_ms","level_draw_ovr_ms",
"render_submit_ms","swap_window_ms","gpu_frame_ms_latest","draw_calls","triangles")
for label,folder in runs:
    path=d/folder/"frame_times.csv"
    if not path.exists():
        print(label,"MISSING",path)
        continue
    data={k:[] for k in keys}
    with path.open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            for k in keys:data[k].append(float(row[k]))
    def val(a,p):
        a=sorted(a);v=(len(a)-1)*p;i=int(v)
        return a[i]*(1-(v-i))+a[min(i+1,len(a)-1)]*(v-i)
    print("\n",label,"frames",len(data["work_ms"]),"Mean-FPS",round(1000/statistics.mean(data["work_ms"]),1))
    print("P95FpsThroughput",round(1000/val(data["work_ms"],.95),1),"P99FpsThroughput",round(1000/val(data["work_ms"],.99),1))
    print("over5ms",sum(x>5 for x in data["work_ms"]),"over8ms",sum(x>8 for x in data["work_ms"]))
    for k in keys:
        arr=data[k]
        print(" %-32s mean %.4f p50 %.4f p95 %.4f p99 %.4f"%(k,statistics.mean(arr),val(arr,.5),val(arr,.95),val(arr,.99)))
