"""Experimental multithread wheel transform A/B: non-focusable, muted, no user files changed."""
from pathlib import Path
import subprocess,os,shutil,time,csv,statistics,hashlib
ROOT=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
GAME=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music")
BUILD=ROOT/"build"/"ctr_native.exe"
EXE=GAME/"ctr-native_wheel_env_qa_20261011.exe"
DBG=GAME/"debug"
PERF=DBG/"perf"
MARKS=("perf.autorun","perf.exit_after_stress","perf.stop_after_frames")
OUTPUT=ROOT/"tests"/"multithread_wheel_env_20261011"
OUTPUT.mkdir(parents=True,exist_ok=True)
N_FRAMES=5000

def log(*a): print(*a,flush=True)
def sha(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def run(label,enabled):
    if any((DBG/n).exists() for n in MARKS):
        raise RuntimeError("Existing perf/wheel markers; no benchmark possible")
    previous={p.name for p in PERF.iterdir() if p.is_dir()}
    settings=GAME/"ctr_settings.cfg"
    old=settings.read_bytes() if settings.exists() else None
    flags={"perf.autorun":"","perf.exit_after_stress":"",
           "perf.stop_after_frames":str(N_FRAMES)+"\n"}
    for name,contents in flags.items():
        (DBG/name).write_text(contents,encoding="ascii")
    startup=subprocess.STARTUPINFO()
    startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow=8
    env=os.environ.copy()
    env["SDL_AUDIODRIVER"]="dummy"
    env["CTR_WHEEL_DIAG_QA"]="1"
    env["CTR_WHEEL_WORKERS_QA"]="1" if enabled else "0"
    env["CTR_WHEEL_VERIFY_QA"]="1" if enabled else "0"
    process=None
    t0=time.monotonic()
    try:
        process=subprocess.Popen([str(EXE)],cwd=str(GAME),
                 env=env,startupinfo=startup,stdin=subprocess.DEVNULL,
                 stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        log("START",label,"pid",process.pid,"frames",N_FRAMES)
        while process.poll() is None and time.monotonic()-t0<180:
            time.sleep(.5)
            sec=int(time.monotonic()-t0)
            if sec>0 and sec%15==0:
                if abs(time.monotonic()-t0-sec)<.6:
                    log("PROGRESS",label,sec)
        if process.poll() is None:
            log("TIMEOUT",label,"only QA process",process.pid)
            process.terminate()
            try:process.wait(timeout=5)
            except subprocess.TimeoutExpired:process.kill()
        log("EXIT",label,"rc",process.poll(),"seconds",round(time.monotonic()-t0,1))
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:process.wait(timeout=5)
            except subprocess.TimeoutExpired: process.kill()
        for name in MARKS:
            (DBG/name).unlink(missing_ok=True)
        if old is not None and settings.exists() and settings.read_bytes()!=old:
            settings.write_bytes(old)
            log("RESTORED original game settings")
    new=[p for p in PERF.iterdir() if p.is_dir() and p.name not in previous]
    if not new: raise RuntimeError(label+": no perf results")
    sess=max(new,key=lambda x:x.stat().st_mtime)
    rt=(sess/"runtime.log").read_text(errors="replace")
    important=[l for l in rt.splitlines() if
        any(x in l for x in ("[WHEEL THREAD QA]","[WHEEL JOB CANDIDATES]","[Jobs]","[PERF TEST] RESULT","PARITY MISMATCH",
                                "ERROR","FATAL"))]
    for l in important[-36:]:
        log("LOG",label,l[:350])
    f=sess/"frame_times.csv"
    with f.open(encoding="utf-8",newline="",errors="replace") as csvfile:
        rows=[r for r in csv.DictReader(csvfile) if
          r["level_id"]=="13" and r["bool_demo_mode"]=="1"
          and r["game_mode1"]=="4194304" and r["loading_stage"]=="-1"]
    if enabled and "[WHEEL THREAD QA] ENV enabled=1" not in rt:
        raise RuntimeError("Thread QA not activated: abort comparison")
    if len(rows)<1200:raise RuntimeError(label+": insufficient Oxide stress measured frames "+str(len(rows)))
    fields=("total_ms","mainframe_execute_instances_ms",
            "mainframe_level_geometry_ms","level_draw_ovr_ms",
            "render_submit_ms","draw_calls","triangles")
    summary={"label":label,"frames":len(rows),"run_dir":str(sess)}
    for field in fields:
        seq=[float(r[field]) for r in rows]
        summary[field+"_mean"]=round(statistics.fmean(seq),4)
        if field=="total_ms":
            summary["p95_frame_ms"]=round(sorted(seq)[int(.95*(len(seq)-1))],4)
            summary["fps_mean"]=round(1000/statistics.fmean(seq),2)
    log("SUMMARY",summary)
    (OUTPUT/(label+"_summary.txt")).write_text(repr(summary)+"\n"+"\n".join(important),encoding="utf-8")
    return summary

if __name__=="__main__":
    assert BUILD.is_file() and BUILD.stat().st_size>10_000_000
    assert not any((DBG/n).exists() for n in MARKS)
    assert not any((GAME/n).exists() for n in ("ctr-native_multithread_qa.exe",))
    assert not EXE.exists() or sha(EXE)==sha(BUILD), "Existing QA binary must match build"
    import subprocess
    q=subprocess.run(["powershell","-NoProfile","-Command",
        "@(Get-Process -Name 'ctr-native','ctr_native','ctr-native_v211_qa' -ErrorAction SilentlyContinue).Count"],
        capture_output=True,text=True)
    assert q.stdout.strip()=="0",("Another game is running, stop benchmark",q.stdout)
    if not EXE.exists(): shutil.copy2(BUILD,EXE)
    log("QA_EXECUTABLE",EXE,"SHA256",sha(EXE))
    baseline=run("single_thread_baseline",False)
    threaded=run("wheel_workers_optin",True)
    gain=100*(threaded["fps_mean"]/baseline["fps_mean"]-1)
    log("RESULT_AB",baseline["fps_mean"],threaded["fps_mean"],
        "percent_gain",round(gain,2),
        "frame_delta_ms",round(threaded["total_ms_mean"]-baseline["total_ms_mean"],4))
    (OUTPUT/"RESULT.txt").write_text(repr({"baseline":baseline,"multithread":threaded,"gain_pct":gain}),encoding="utf-8")
    log("MULTITHREAD_WHEEL_AB_COMPLETED; main ctr-native.exe untouched")
