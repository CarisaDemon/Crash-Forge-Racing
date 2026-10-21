"""Final SwapWindow A/B/A: decouple 200Hz ON, OFF, ON.
Isolated non-focusable test copy. No input. Leaves installed game and data unchanged.
"""
from pathlib import Path
import csv, os, time, subprocess, shutil, hashlib, json, statistics, re
ROOT=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
GAME=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music")
DEBUG=GAME/"debug"; PERF=DEBUG/"perf"
ORIGINAL=GAME/"ctr-native.exe"
QA=GAME/"ctr-native_swap_decouple_qa_20261011.exe"
SETTINGS=GAME/"ctr_settings.cfg"
DECOUPLE=DEBUG/"unlimited_present_decouple.enable"
HOLD=DEBUG/"unlimited_present_decouple.enable.qa_hold_20261011"
OUT=ROOT/"tests"/"swap_decouple_final_20261011"
OUT.mkdir(parents=True,exist_ok=True)
MARKERS={"perf.autorun":"","perf.exit_after_stress":"",
         "perf.stop_after_frames":"5000\n","swap_cpu_profile.enable":""}
RUNS=(("decoupled_A",True),("present_every_frame",False),("decoupled_B",True))
def log(*a):print(*a,flush=True)
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def game_open():
    try:
        p=subprocess.run(["tasklist","/FI","IMAGENAME eq ctr-native.exe","/FO","CSV","/NH"],
                         capture_output=True,text=True,timeout=6)
        return p.returncode!=0 or '"ctr-native.exe"' in p.stdout.lower()
    except (OSError,subprocess.TimeoutExpired):return True
def pct(values,p):
    return sorted(values)[int((len(values)-1)*p)]
def analyze(session,label,on):
    runtime=(session/"runtime.log").read_text(encoding="utf8",errors="replace")
    result=re.findall(r"\[PERF TEST\] RESULT frames=5000[^\r\n]*",runtime)
    if not result:raise RuntimeError(label+" missing 5000-frame test")
    x=[]
    with (session/"frame_times.csv").open("r",encoding="utf8",errors="replace",newline="") as f:
        for row in csv.DictReader(f):
            if all(row.get(k)==v for k,v in
                (("level_id","13"),("game_mode1","4194304"),
                 ("bool_demo_mode","1"),("loading_stage","-1"))):
                x.append(row)
    assert len(x)>4900,len(x)
    cols=["total_ms","work_ms","swap_window_ms","mainframe_level_geometry_ms",
          "mainframe_execute_instances_ms","render_submit_ms",
          "gpu_frame_ms_latest","high_refresh_wait_ms",
          "draw_calls","triangles"]
    vals={k:[float(r[k]) for r in x] for k in cols}
    ans={"run":label,"decoupled":on,"session":session.name,
         "frames":len(x),"result":result[-1]}
    for key,v in vals.items():
        ans[key]={"avg":round(statistics.fmean(v),4),
                  "p95":round(pct(v,.95),4),
                  "p99":round(pct(v,.99),4),
                  "max":round(max(v),3)}
    ans["fps"]=round(1000/statistics.fmean(vals["total_ms"]),2)
    ans["frame_gt5"]=sum(v>5 for v in vals["total_ms"])
    ans["swap_gt2"]=sum(v>2 for v in vals["swap_window_ms"])
    ans["swap_gt5"]=sum(v>5 for v in vals["swap_window_ms"])
    ans["swap_nonzero"]=sum(v>.008 for v in vals["swap_window_ms"])
    ans["swap_watchdog_events"]=[line for line in runtime.splitlines()
                                if "swap watchdog" in line][-14:]
    cpu_probe=[line for line in runtime.splitlines() if "[SWAP CPU QA] frames=" in line]
    ans["cpu_probe_batches"]=cpu_probe[-10:]
    hits=[line for line in runtime.splitlines() if "Unlimited present decouple: ON" in line]
    assert bool(hits)==on,(label,"marker mismatch",hits)
    assert cpu_probe,"GetThreadTimes diagnostic inactive"
    (OUT/(label+".json")).write_text(json.dumps(ans,indent=2),encoding="utf-8")
    log("RUN_SUMMARY",json.dumps({k:v for k,v in ans.items()
         if k not in ("result","cpu_probe_batches","swap_watchdog_events")}))
    for entry in cpu_probe[-3:]:log("SWAP_CPU_DIAG",label,entry)
    for entry in ans["swap_watchdog_events"][-4:]:log("WATCHDOG",label,entry)
    return ans
def run(label,on,original_settings):
    assert not game_open()
    assert not HOLD.exists()
    assert DECOUPLE.exists()
    assert not any((DEBUG/f).exists() for f in MARKERS)
    previous={p.name for p in PERF.iterdir() if p.is_dir()}
    child=None
    if not on:os.replace(DECOUPLE,HOLD)
    for path,data in MARKERS.items():(DEBUG/path).write_text(data,encoding="ascii")
    env=os.environ.copy()
    env["SDL_AUDIODRIVER"]="dummy"
    si=subprocess.STARTUPINFO()
    si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=8
    t0=time.monotonic()
    try:
        child=subprocess.Popen([str(QA)],cwd=str(GAME),env=env,startupinfo=si,
                               stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
        log("RUN_BEGIN",label,"pid",child.pid,"decouple",on)
        last=0
        while child.poll() is None and time.monotonic()-t0<165:
            time.sleep(.55)
            elapsed=int(time.monotonic()-t0)
            if elapsed//15>last:
                last=elapsed//15
                log("RUN_PROGRESS",label,elapsed)
                if game_open():raise RuntimeError("user game opened; aborting QA")
        if child.poll() is None:raise RuntimeError("QA timed out")
        log("RUN_EXIT",label,hex(child.returncode&0xffffffff),
            "elapsed",round(time.monotonic()-t0,2))
    finally:
        if child is not None and child.poll() is None:
            child.terminate()
            try:child.wait(timeout=5)
            except subprocess.TimeoutExpired:child.kill()
        for name in MARKERS:(DEBUG/name).unlink(missing_ok=True)
        if HOLD.exists():os.replace(HOLD,DECOUPLE)
        if SETTINGS.exists() and SETTINGS.read_bytes()!=original_settings:
            SETTINGS.write_bytes(original_settings)
            log("SETTINGS_RESTORED_IDENTICAL",label)
        assert DECOUPLE.exists()
        assert not HOLD.exists()
    added=[p for p in PERF.iterdir() if p.is_dir() and p.name not in previous]
    assert added,"no profiler folder"
    return analyze(max(added,key=lambda p:p.stat().st_mtime),label,on)
if __name__=="__main__":
    assert ORIGINAL.exists() and ORIGINAL.stat().st_size>10000000
    assert SETTINGS.exists() and DECOUPLE.exists()
    assert not HOLD.exists() and not QA.exists() and not game_open()
    original_settings=SETTINGS.read_bytes()
    initial_main_hash=sha(ORIGINAL)
    shutil.copy2(ORIGINAL,QA)
    assert sha(QA)==initial_main_hash
    log("BASE_EXE_SHA256",initial_main_hash)
    logs=[]
    try:
        for label,on in RUNS:logs.append(run(label,on,original_settings))
        (OUT/"RESULTS.json").write_text(json.dumps(logs,indent=2),encoding="utf8")
        for entry in logs:
            log("COMPARE",entry["run"],"fps",entry["fps"],
                "p95",entry["total_ms"]["p95"],
                "swap_p95",entry["swap_window_ms"]["p95"],
                "swap_frames_gt5",entry["swap_gt5"],
                "draws",entry["draw_calls"]["avg"],
                "tris",entry["triangles"]["avg"])
    finally:
        for name in MARKERS:(DEBUG/name).unlink(missing_ok=True)
        if HOLD.exists():os.replace(HOLD,DECOUPLE)
        if SETTINGS.exists() and SETTINGS.read_bytes()!=original_settings:
            SETTINGS.write_bytes(original_settings)
        try:QA.unlink();log("QA_BINARY_REMOVED")
        except FileNotFoundError:pass
        except PermissionError:log("QA_BINARY_COULD_NOT_BE_REMOVED")
        log("USER_MAIN_EXE_IDENTICAL",sha(ORIGINAL)==initial_main_hash)
        log("USER_SETTINGS_IDENTICAL",SETTINGS.read_bytes()==original_settings)
        log("USER_DECOUPLE_MARKER_RESTORED",DECOUPLE.exists())
