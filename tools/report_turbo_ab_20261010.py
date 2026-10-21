"""Compare automatic Oxide Station benchmark measurements from QA sweep runs.
Requires 5000-frame [PERF TEST] RESULT in mode runtime logs.
"""
from pathlib import Path
import csv,re,statistics
base=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010")
out=base/"debug"/"qa_sweeps"
cols=["work_ms","mainframe_level_geometry_ms","mainframe_execute_instances_ms",
      "level_draw_ovr_ms","render_submit_ms","draw_otag_parse_ms",
      "gpu_frame_ms_latest","renderer_vertex_upload_ms","renderer_draw_triangles_ms",
      "draw_all_splits_ms","draw_calls","triangles"]
def pct(s,f):
    s=sorted(s);q=(len(s)-1)*f;i=int(q)
    return s[i]*(1-(q-i))+s[min(i+1,len(s)-1)]*(q-i)
def load(name):
    log=(out/(name+"_runtime.log")).read_text(encoding="utf-8",errors="replace")
    run=re.search(r"capturing frame times:\s+(debug/perf/[^\s]+/frame_times\.csv)",log)
    start=re.search(r"measurement started at profiler frame=(\d+)",log)
    finish=re.search(r"RESULT frames=(\d+)\s+avg=([\d.]+)ms.*fps=([\d.]+)",log)
    if not run or not start or not finish:
        print(name,"INCOMPLETE",bool(run),bool(start),bool(finish))
        return None
    src=base/Path(run.group(1).replace('/','\\'))
    # pathlib on Linux-like Python? Python running on Windows, slash path matches.
    s=int(start.group(1));n=int(finish.group(1))
    values=[]
    with src.open(encoding="utf-8-sig",newline="") as f:
        for r in csv.DictReader(f):
            try:idx=int(r["frame_index"])
            except:continue
            if s<=idx<s+n:values.append(r)
    if not values:
        print(name,"MEASUREMENT EMPTY",src,s,n)
        return None
    print("MODE",name,"frames",len(values),"engine_avg",finish.group(2),"engine_fps",finish.group(3),"source",src.parent.name)
    stats={}
    for c in cols:
        ar=[float(r.get(c,0) or 0) for r in values]
        stats[c]=(statistics.mean(ar),pct(ar,.95),pct(ar,.99))
        print(" %-32s avg=%7.3f p95=%7.3f p99=%7.3f"%(c,*stats[c]))
    good=sum(float(r["work_ms"])<=5.0 for r in values)
    print(" below5ms",good,"/",len(values),"(",round(good/len(values)*100,1),"%)")
    return stats

data={}
for name in ("baseline","gpu","depth","ground","interop","cull_ccw","cull_cw","early","cull_faces","early_faces","ot_marker","strict","strict_near","strict_640","strict_900","strict_1200","stream","nclip_verify","nclip_fast"):
    if (out/(name+"_runtime.log")).exists():
        data[name]=load(name)
if data.get("baseline"):
    for name in ("gpu","depth","ground","interop","cull_ccw","cull_cw","early","cull_faces","early_faces","ot_marker","strict","strict_near","strict_640","strict_900","strict_1200","stream","nclip_verify","nclip_fast"):
        if data.get(name):
            print("COMPARE",name,"vs baseline")
            for c in cols:
                old=data["baseline"][c];new=data[name][c]
                print(" %-32s avg %+.1f%% p95 %+.1f%%"%(
                  c,(new[0]/old[0]-1)*100 if old[0] else 0,
                  (new[1]/old[1]-1)*100 if old[1] else 0))
