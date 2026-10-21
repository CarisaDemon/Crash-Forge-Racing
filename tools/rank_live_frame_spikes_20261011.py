from pathlib import Path
import csv,io,statistics,collections
P=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf\2026-10-11_21-14-41_v2.0.8\frame_times.csv")
CHUNK=680000
N=70
with P.open("rb") as f:
    head=f.readline().decode(errors="replace").strip()
    end=f.seek(0,2)
    rows=[]
    for k in range(N):
        offset=max(0,int((end-CHUNK)*k/(N-1)))
        f.seek(offset)
        if offset:f.readline()
        block=f.read(CHUNK).decode("utf-8",errors="replace")
        if "\n" not in block:continue
        text=block.rsplit("\n",1)[0]+"\n"
        for r in csv.DictReader(io.StringIO(head+"\n"+text)):
            if r.get("level_id")=="12" and r.get("game_mode1")=="4194304" and r.get("loading_stage")=="-1":
                rows.append(r)
print("REAL_GAMEPLAY_LEVEL_12_SAMPLED",len(rows))
cols=["work_ms","swap_window_ms","mainframe_level_geometry_ms","mainframe_execute_instances_ms",
"render_submit_ms","draw_otag_parse_ms","mainframe_effects_ms","gpu_frame_ms_latest",
"draw_calls","triangles","shader_switches","texture_binds","mainframe_render_vsync_ms",
"platform_end_frame_ms","game_logic_ms","mainframe_ui_ms"]
groups={
    "fast_under_3ms":[r for r in rows if float(r["work_ms"])<3],
    "medium_3to5ms":[r for r in rows if 3<=float(r["work_ms"])<5],
    "slow_5to10ms":[r for r in rows if 5<=float(r["work_ms"])<10],
    "very_slow_over_10ms":[r for r in rows if float(r["work_ms"])>=10],
}
for name,group in groups.items():
    print("\nGROUP",name,"FRAMES",len(group))
    if not group:continue
    for col in cols:
        try:
            nums=[float(r[col]) for r in group]
            print(col,"mean",round(statistics.mean(nums),3),"median",round(statistics.median(nums),3))
        except (ValueError,KeyError):pass
slow=groups["slow_5to10ms"]+groups["very_slow_over_10ms"]
print("\nSLOW_FRAME_CAUSE_COUNTS",len(slow))
counts=collections.Counter()
for r in slow:
    swap=float(r["swap_window_ms"])
    geo=float(r["mainframe_level_geometry_ms"])
    submit=float(r["render_submit_ms"])
    bots=float(r["mainframe_execute_instances_ms"])
    effects=float(r["mainframe_effects_ms"])
    if swap>=2:counts["swap_2plus"]+=1
    if geo>=1.3:counts["geometry_1.3plus"]+=1
    if submit>=1:counts["submit_1plus"]+=1
    if bots>=.8:counts["models_.8plus"]+=1
    if effects>=.75:counts["effects_.75plus"]+=1
print(counts)
for r in sorted(slow,key=lambda r:float(r["work_ms"]),reverse=True)[:17]:
    print("SLOW",r["frame_index"],r["work_ms"],"swap",r["swap_window_ms"],
         "geo",r["mainframe_level_geometry_ms"],"models",r["mainframe_execute_instances_ms"],
         "submit",r["render_submit_ms"],"effects",r["mainframe_effects_ms"],
         "draw",r["draw_calls"],"tri",r["triangles"])
