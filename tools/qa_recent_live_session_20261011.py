from pathlib import Path
import csv,io,statistics,collections,math
P=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf\2026-10-11_21-14-41_v2.0.8\frame_times.csv")
with P.open("rb") as f:
    head=f.readline().decode("utf8",errors="replace").rstrip("\r\n")
    length=f.seek(0,2)
    start=max(0,length-24*1024*1024)
    f.seek(start)
    if start: f.readline()
    buf=f.read().decode("utf8",errors="replace")
    if not buf.endswith("\n"):buf=buf.rsplit("\n",1)[0]+"\n"
rows=list(csv.DictReader(io.StringIO(head+"\n"+buf)))
print("FILE_BYTES",length,"SAMPLED_LAST_RECORDS",len(rows),"FIRST_LAST_FRAME",rows[0].get("frame_index"),rows[-1].get("frame_index"))
groups=collections.defaultdict(list)
for r in rows:
    try:
        mode=int(r["game_mode1"]); level=int(r["level_id"])
        # gameplay: 0x20000 and not 0x1 pause; menu and loading excluded
        playing=bool(mode&0x20000) and not (mode&1) and not(mode&0x2000) and int(r["loading_stage"])==-1
        group=("PLAY" if playing else "OTHER",level,hex(mode))
        groups[group].append(r)
    except (ValueError,KeyError): continue
cols=["total_ms","work_ms","swap_window_ms","mainframe_level_geometry_ms","level_sky_ms","level_draw_ovr_ms","mainframe_execute_instances_ms","render_submit_ms","gpu_frame_ms_latest","draw_calls","triangles"]
def stats(rr):
    def val(c):
        try:return [float(r[c]) for r in rr]
        except: return []
    for c in cols:
        a=val(c)
        if not a:continue
        print(" ",c,"mean",round(statistics.fmean(a),3),"p95",round(sorted(a)[int(.95*(len(a)-1))],3),"p99",round(sorted(a)[int(.99*(len(a)-1))],3))
    frame=val("total_ms");swap=val("swap_window_ms")
    if frame and swap:print("  >5ms",sum(x>5 for x in frame),"swap>=5ms",sum(x>=5 for x in swap),"fps",round(1000/statistics.fmean(frame),1))
for key,rr in sorted(groups.items(),key=lambda kv:len(kv[1]),reverse=True)[:12]:
    print("GROUP",key,"FRAMES",len(rr),"FIRST_LAST",rr[0]["frame_index"],rr[-1]["frame_index"])
    if len(rr)>=400:stats(rr)
playing=[r for k,v in groups.items() if k[0]=="PLAY" for r in v]
print("PLAYING_TOTAL",len(playing))
if playing:
    swap=[(float(r["swap_window_ms"]),r["frame_index"],r["level_id"]) for r in playing]
    print("TOP_PLAY_SWAP",sorted(swap,reverse=True)[:15])
