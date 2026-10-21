"""Crash Forge Racing: three-way presentation pacing comparison.
Fully unattended non-focusable Windows x86 QA; NO input, master volume, or
game launcher changes. Uses a byte-identical copy of the regular game EXE.
Preserves ctr_settings.cfg byte-for-byte and removes all temporary markers.
Aborts immediately if the normal game is opened by the user.
"""
from pathlib import Path
import csv,hashlib,json,os,statistics,subprocess,time,re,shutil
from datetime import datetime
GAME=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music")
ROOT=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
DBG=GAME/"debug"
PERF=DBG/"perf"
MAIN=GAME/"ctr-native.exe"
QA=GAME/"ctr-native_swap_pacing_qa_20261011.exe"
SETTINGS=GAME/"ctr_settings.cfg"
OUT=ROOT/"tests"/"swap_pacing_20261011"
OUT.mkdir(parents=True,exist_ok=True)
MARKERS={
    "perf.autorun":"",
    "perf.exit_after_stress":"",
    "perf.stop_after_frames":"5000\n",
    "swap_cpu_profile.enable":""
}
RUNS=[("unlimited",7),("cap240",5),("cap200",4)]
MAX_SECONDS=160
def say(*parts):print(*parts,flush=True)
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def user_game_open():
    try:
        r=subprocess.run(["tasklist","/FI","IMAGENAME eq ctr-native.exe",
                          "/FO","CSV","/NH"],
                          capture_output=True,text=True,timeout=7)
        if r.returncode != 0:return True
        return '"ctr-native.exe"' in r.stdout.lower()
    except (OSError,subprocess.TimeoutExpired):return True
def quantile(v,q):
    x=sorted(v)
    return x[int((len(x)-1)*q)]
def update_setting(data,mode):
    s=data.decode("utf-8")
    assert s.count("fps_limit_mode=")==1
    s2=re.sub(r"(?m)^fps_limit_mode=\d+$",f"fps_limit_mode={mode}",s,count=1)
    assert s2 != s or mode==7
    return s2.encode("utf-8")
def summary(session,label,mode):
    runtime=(session/"runtime.log").read_text(encoding="utf8",errors="replace")
    assert "[PERF TEST] RESULT frames=5000" in runtime, "benchmark incomplete"
    logs=[s for s in runtime.splitlines() if ("[SWAP CPU QA]" in s
          or "[PERF TEST] RESULT" in s
          or "swap watchdog" in s
          or "FPS limit:" in s)]
    for s in logs[-17:]:say("QA_LOG",label,s[:320])
    points=[]
    with (session/"frame_times.csv").open(encoding="utf-8",newline="",errors="replace") as f:
        for row in csv.DictReader(f):
            if (row.get("level_id")=="13" and
                row.get("game_mode1")=="4194304" and
                row.get("bool_demo_mode")=="1" and
                row.get("loading_stage")=="-1"):
                points.append(row)
    assert len(points)>=4900,f"not enough Oxide frames: {len(points)}"
    keys=("total_ms","work_ms","swap_window_ms","mainframe_level_geometry_ms",
          "mainframe_execute_instances_ms","render_submit_ms",
          "mainframe_effects_ms","high_refresh_wait_ms",
          "gpu_frame_ms_latest","draw_calls","triangles")
    out={"mode":label,"fps_limit_mode":mode,"frames":len(points),
         "session":session.name,"log":logs[-60:]}
    for key in keys:
        values=[float(row[key]) for row in points]
        out[key]={
            "mean":round(statistics.fmean(values),4),
            "p95":round(quantile(values,.95),4),
            "p99":round(quantile(values,.99),4)
        }
    w=[float(row["work_ms"]) for row in points]
    s=[float(row["swap_window_ms"]) for row in points]
    t=[float(row["total_ms"]) for row in points]
    out["work_fps"]=round(1000/statistics.fmean(w),2)
    out["wall_fps"]=round(1000/statistics.fmean(t),2)
    out["frames_work_over_5ms"]=sum(v>5 for v in w)
    out["frames_total_over_5ms"]=sum(v>5 for v in t)
    out["swap_over_2ms"]=sum(v>2 for v in s)
    out["swap_over_5ms"]=sum(v>5 for v in s)
    matches=re.findall(r"\[SWAP CPU QA\] frames=\d+ wall=([\d.]+)ms cpu=([\d.]+)ms blocked~=([\d.]+)ms",runtime)
    assert matches,"swap CPU profiler did not run; baseline is invalid"
    out["swap_cpu_probe_batches"]=len(matches)
    out["swap_cpu_wall_mean"]=round(statistics.fmean(float(x[0]) for x in matches),4)
    out["swap_cpu_thread_mean"]=round(statistics.fmean(float(x[1]) for x in matches),4)
    out["swap_cpu_blocked_mean"]=round(statistics.fmean(float(x[2]) for x in matches),4)
    (OUT/f"{label}.json").write_text(json.dumps(out,indent=2),encoding="utf8")
    small={k:v for k,v in out.items() if k!="log"}
    say("SUMMARY",label,json.dumps(small))
    return out
def one_run(label,mode,original):
    assert not user_game_open(),"the user has opened their game; abort safely"
    assert not any((DBG/p).exists() for p in MARKERS),"Another test owns markers"
    existing={p.name for p in PERF.iterdir() if p.is_dir()}
    SETTINGS.write_bytes(update_setting(original,mode))
    for filename,data in MARKERS.items():
        (DBG/filename).write_text(data,encoding="ascii")
    si=subprocess.STARTUPINFO()
    si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=8
    env=os.environ.copy()
    env["SDL_AUDIODRIVER"]="dummy"
    started=time.monotonic()
    p=None
    try:
        p=subprocess.Popen([str(QA)],cwd=str(GAME),env=env,startupinfo=si,
                           stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
        say("START",label,"pid",p.pid,"200Hz monitor, 5000 frames")
        last=0
        while p.poll() is None and time.monotonic()-started<MAX_SECONDS:
            time.sleep(.55)
            elapsed=int(time.monotonic()-started)
            if elapsed//10>last:
                last=elapsed//10
                say("PROGRESS",label,elapsed)
                if user_game_open():
                    raise RuntimeError("User game reopened; ending only QA process")
        if p.poll() is None:raise RuntimeError("QA timeout")
        say("EXIT",label,hex(p.returncode & 0xffffffff),
            "elapsed",round(time.monotonic()-started,1))
    finally:
        if p and p.poll() is None:
            p.terminate()
            try:p.wait(timeout=4)
            except subprocess.TimeoutExpired:p.kill()
        for filename in MARKERS:
            (DBG/filename).unlink(missing_ok=True)
        SETTINGS.write_bytes(original)
    new=[p for p in PERF.iterdir() if p.is_dir() and p.name not in existing]
    assert new,"No new perf session"
    session=max(new,key=lambda d:d.stat().st_mtime)
    return summary(session,label,mode)
def main():
    assert not user_game_open(),"Normal game is running; do not benchmark"
    assert MAIN.is_file() and MAIN.stat().st_size>10000000
    assert not QA.exists(),"QA exe name collision"
    assert SETTINGS.is_file()
    original=SETTINGS.read_bytes()
    shutil.copy2(MAIN,QA)
    assert sha(QA)==sha(MAIN)
    say("QA_GAME_EXE_COPY",QA,"SHA256",sha(QA))
    results=[]
    try:
        for label,mode in RUNS:
            results.append(one_run(label,mode,original))
    finally:
        for filename in MARKERS:(DBG/filename).unlink(missing_ok=True)
        SETTINGS.write_bytes(original)
        if QA.is_file():
            try: QA.unlink()
            except PermissionError: say("NOTE QA EXE locked, retained")
        say("RESTORED_USER_SETTINGS_SHA256",sha(SETTINGS)==hashlib.sha256(original).hexdigest())
        say("USER_MAIN_EXE_UNCHANGED",MAIN.is_file())
    (OUT/"AB_RESULT.json").write_text(json.dumps(results,indent=2),encoding="utf8")
    for r in results:
        say("RESULT",r["mode"],
            "actual_wall_fps",r["wall_fps"],
            "work_fps",r["work_fps"],
            "p95_total_ms",r["total_ms"]["p95"],
            "swap_p95_ms",r["swap_window_ms"]["p95"],
            "slow_swap_frames",r["swap_over_2ms"],
            "cpu_ms",r["swap_cpu_thread_mean"],
            "blocked_ms",r["swap_cpu_blocked_mean"],
            "triangles",r["triangles"]["mean"])
if __name__=="__main__":main()
