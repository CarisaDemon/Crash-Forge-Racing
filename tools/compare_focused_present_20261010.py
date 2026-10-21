"""Analyze focused Crash Cove 5000-frame Windows presentation A/B.
Exclude intro/menu; only rows inside '[PERF TEST] measurement started' interval.
"""
from pathlib import Path
import csv,re,statistics
root=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010")
qa=root/"debug"/"focused_track_AB"
keys=("work_ms","swap_window_ms","gpu_frame_ms_latest",
      "mainframe_level_geometry_ms","level_sky_ms","level_draw_ovr_ms",
      "mainframe_execute_instances_ms","render_submit_ms","draw_otag_parse_ms",
      "renderer_vertex_upload_ms","renderer_draw_triangles_ms",
      "draw_calls","triangles")
def stats(a):
    v=sorted(a);n=len(v);pi=lambda q:v[int((n-1)*q)]
    return (statistics.mean(a),pi(.50),pi(.95),pi(.99),max(a))
def number(row,k):
    try:return float(row.get(k,0) or 0)
    except:return 0.
group={}
for mode in ("window","fullscreen"):
    log=qa/(mode+"_runtime.log")
    if not log.exists():print(mode,"NO LOG");continue
    txt=log.read_text(encoding="utf-8",errors="replace")
    run=re.search(r"capturing frame times:\s+(debug/perf/[^\s]+/frame_times\.csv)",txt)
    begin=re.search(r"measurement started at profiler frame=(\d+)",txt)
    finish=re.search(r"RESULT frames=(\d+) avg=([\d.]+)ms.*fps=([\d.]+)",txt)
    boots=len(re.findall(r"launch track=CRASH_COVE",txt))
    print("MODE",mode,"FOCUSED",("FOCUSABLE gameplay benchmark" in txt),
      "BOOT_CRASH_COVE",boots,"PERF_MARKERS",bool(run),bool(begin),bool(finish),
      "SWAP_CPU_QA_REPORTS",txt.count("[SWAP CPU QA] frames="))
    if not all((run,begin,finish)) or not boots:continue
    path=root/Path(run.group(1).replace("/", "\\"))
    start=int(begin.group(1));count=int(finish.group(1))
    with path.open(encoding="utf-8-sig",newline="") as h:
        rows=[r for r in csv.DictReader(h)
            if start<=int(r["frame_index"])<start+count]
    if not rows: print(mode,"ERROR missing frame rows in",path);continue
    print("FRAMES",len(rows),"LOG_FPS",finish.group(3),"START",start)
    values={}
    for k in keys:
        a=[number(r,k) for r in rows]
        values[k]=stats(a)
        print(" %-35s avg=%7.3f median=%7.3f p95=%7.3f p99=%7.3f max=%8.3f"%(k,*values[k]))
    work=[number(r,"work_ms") for r in rows]
    swaps=[number(r,"swap_window_ms") for r in rows]
    print("FPS_FROM_WORK",round(1000/values["work_ms"][0],2),
      "BELOW_200FPS",sum(x>5 for x in work),
      "SWAP_OVER_5MS",sum(x>5 for x in swaps),
      "SWAP_GT_50pct_FRAME",sum(s>0.5*w for s,w in zip(swaps,work)))
    group[mode]=values
if len(group)==2:
    print("DELTA FULLSCREEN_MINUS_WINDOW negative milliseconds = faster")
    for k in keys:
        a=group["window"][k][0];b=group["fullscreen"][k][0]
        print(" %-36s delta=%+8.3f relative=%+6.2f%%"%(k,b-a,(100*(b/a-1) if a else 0)))
