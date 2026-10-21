"""Compare per-frame sky work between baseline and cached Coco Park sessions.
Read-only, excludes startup and menu by using PERF TEST measurement interval.
"""
import csv,re,statistics
from pathlib import Path
root=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010")
qa=root/"debug"/"qa_sweeps"
cols=["work_ms","mainframe_level_geometry_ms","level_sky_ms",
      "level_draw_ovr_ms","mainframe_execute_instances_ms",
      "render_submit_ms","gpu_frame_ms_latest","swap_window_ms",
      "draw_calls","triangles"]
def quant(arr,t):
    arr=sorted(arr);v=(len(arr)-1)*t;i=int(v)
    return arr[i]*(1-(v-i))+arr[min(i+1,len(arr)-1)]*(v-i)
stats={}
for m in ("baseline","cached"):
    p=qa/("sky_"+m+"_runtime.log")
    if not p.exists():
        print(m,"not run")
        continue
    s=p.read_text(encoding="utf-8",errors="replace")
    run=re.search(r"capturing frame times:\s+(debug/perf/[^\s]+/frame_times\.csv)",s)
    start=re.search(r"measurement started at profiler frame=(\d+)",s)
    finish=re.search(r"RESULT frames=(\d+) avg=([\d.]+)ms.*fps=([\d.]+)",s)
    if not all((run,start,finish)):
        print(m,"incomplete",bool(run),bool(start),bool(finish))
        continue
    source=root/Path(run.group(1).replace("/", "\\"))
    begin=int(start.group(1));count=int(finish.group(1))
    with source.open(encoding="utf-8-sig",newline="") as h:
        data=[r for r in csv.DictReader(h) if begin<=int(r["frame_index"])<begin+count]
    if not data:print(m,"NO MEASURED FRAMES",source);continue
    print("MODE",m,"frames",len(data),"driver_fps",finish.group(3),"session",source.parent.name)
    metrics={}
    for key in cols:
        vals=[float(r.get(key,0) or 0) for r in data]
        metrics[key]=(statistics.mean(vals),quant(vals,.95),quant(vals,.99))
        print("  %-36s avg=%7.3f p95=%7.3f p99=%7.3f"%(key,*metrics[key]))
    fast=sum(float(r.get("work_ms") or 0)<=5 for r in data)
    print("  under 5ms:",round(100*fast/len(data),2),"%")
    stats[m]=metrics
if all(x in stats for x in ("baseline","cached")):
    print("DELTA cached-baseline; negative timings are better")
    for k in cols:
        a=stats["baseline"][k][0];b=stats["cached"][k][0]
        print("  %-36s delta=%+.4fms change=%+.1f%%"%(k,b-a,100*(b/a-1) if a else 0))
