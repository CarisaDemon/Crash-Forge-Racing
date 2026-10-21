"""Rank independent hot paths for low-FPS frames in a focused Crash Cove stress test.
Only measured 5000 frames; no game modifications or assumptions on nested scopes.
"""
import csv,statistics,re
from pathlib import Path
from collections import Counter
root=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010")
qa=root/"debug"/"focused_track_AB"
groups={}
top=["mainframe_level_geometry_ms","mainframe_execute_instances_ms",
"render_submit_ms","swap_window_ms","game_logic_ms","mainframe_ui_ms",
"mainframe_effects_ms","mainframe_other_ms"]
nested=["level_draw_ovr_ms","level_sky_ms","draw_otag_parse_ms",
"renderer_vertex_upload_ms","renderer_draw_triangles_ms","renderer_update_vram_ms"]
def v(r,k):
 try:return float(r.get(k,0) or 0)
 except:return 0.
for mode in ("window","fullscreen"):
    s=(qa/(mode+"_runtime.log")).read_text(encoding="utf-8",errors="replace")
    p=re.search(r"capturing frame times:\s+(debug/perf/[^\s]+/frame_times\.csv)",s)
    start=re.search(r"measurement started at profiler frame=(\d+)",s)
    finish=re.search(r"RESULT frames=(\d+) avg=([\d.]+)ms.*fps=([\d.]+)",s)
    if not all((p,start,finish)):print(mode,"missing run");continue
    a=int(start.group(1));b=a+int(finish.group(1))
    with (root/Path(p.group(1).replace("/","\\"))).open(encoding="utf-8-sig",newline="") as f:
        rows=[r for r in csv.DictReader(f) if a<=int(r["frame_index"])<b]
    slow=[r for r in rows if v(r,"work_ms")>5]
    fast=[r for r in rows if v(r,"work_ms")<=5]
    print("\nMODE",mode,"FRAMES",len(rows),"SLOW over 5ms",len(slow),"AVG FPS",round(1000/statistics.mean(v(r,"work_ms") for r in rows),1))
    print("SLOW work avg",round(statistics.mean(v(r,"work_ms") for r in slow),3),"fast avg",round(statistics.mean(v(r,"work_ms") for r in fast),3))
    print("DOMINANT slow",Counter(r.get("dominant_bucket","?") for r in slow).most_common(15))
    print("DOMINANT fast",Counter(r.get("dominant_bucket","?") for r in fast).most_common(8))
    for key in top+nested:
        if key not in rows[0]:continue
        a=statistics.mean(v(r,key) for r in slow)
        b=statistics.mean(v(r,key) for r in fast)
        if a<.02 and b<.02:continue
        print("%-39s slow=%7.3f fast=%7.3f delta=%+7.3f"%(key,a,b,a-b))
    for key in ("draw_calls","triangles","gpu_frame_ms_latest"):
        if key not in rows[0]:continue
        a=statistics.mean(v(r,key) for r in slow)
        b=statistics.mean(v(r,key) for r in fast)
        print("WORKLOAD %-30s slow=%8.2f fast=%8.2f delta=%8.2f"%(key,a,b,a-b))
    slices=[]
    for i in range(5):
        subset=rows[i*1000:(i+1)*1000]
        slices.append((i,
            round(statistics.mean(v(r,"work_ms") for r in subset),3),
            sum(v(r,"work_ms")>5 for r in subset),
            round(statistics.mean(v(r,"draw_calls") for r in subset),1)))
    print("CAMERA SEGMENTS (1000frames avg work, #>5ms, draws)",slices)
