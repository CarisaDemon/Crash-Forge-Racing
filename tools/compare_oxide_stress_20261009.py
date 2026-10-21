"""Compare Oxide eight-bot stress CSV captures. Read-only utility."""
from pathlib import Path
import csv, sys, statistics
base = Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf")
runs = sys.argv[1:] or ["2026-10-09_00-06-55_v2.0.8","2026-10-09_01-23-50_v2.0.8"]
metrics = ["total_ms","mainframe_level_geometry_ms","level_draw_ovr_ms","mainframe_execute_instances_ms","mainframe_effects_ms","render_submit_ms","draw_otag_parse_ms","gpu_frame_ms_latest","draw_calls","triangles"]
for run in runs:
    path=base/run/"frame_times.csv"
    if not path.exists():
        print("MISSING",run);continue
    values={key:[] for key in metrics}
    with path.open(encoding="utf-8",errors="replace",newline="",buffering=4*1024*1024) as f:
        for row in csv.DictReader(f):
            if row.get("level_id")!="13" or row.get("bool_demo_mode")!="1" or row.get("game_mode1")!="4194304" or row.get("loading_stage")!="-1":
                continue
            try:
                for k in metrics:values[k].append(float(row[k]))
            except (ValueError,KeyError):
                for k in metrics:values[k].clear()
                print("INVALID_ROW",run);break
    n=len(values["total_ms"])
    if not n:print("NO_OXIDE_STRESS",run);continue
    t=sorted(values["total_ms"])
    print("RUN",run,"frames",n,"FPS",round(1000/statistics.fmean(t),2),"avg_ms",round(statistics.fmean(t),4),"p95_ms",round(t[int(.95*(n-1))],4),"p99_ms",round(t[int(.99*(n-1))],4),"slow_200_pct",round(100*sum(x>5 for x in t)/n,3))
    print("BREAKDOWN", " ".join(k+"="+str(round(statistics.fmean(v),4)) for k,v in values.items() if k!="total_ms"))
