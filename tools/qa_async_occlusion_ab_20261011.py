"""Crash Forge Racing async occlusion QA. Baseline vs opt-in with verified fallback.
No keyboard/mouse focus, separate EXE, no master-audio changes.
"""
from pathlib import Path
import os,subprocess,shutil,time,csv,statistics,hashlib,json
ROOT=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
GAME=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music")
BUILD=ROOT/"build"/"ctr_native.exe"
EXE=GAME/"ctr-native_async_occ_qa_20261011.exe"
DEBUG=GAME/"debug"
PERF=DEBUG/"perf"
MARKS={"perf.autorun":"","perf.exit_after_stress":"",
       "perf.stop_after_frames":"5000\n"}
QA=ROOT/"tests"/"async_occlusion_20261011"
QA.mkdir(exist_ok=True,parents=True)
def log(*a):print(*a,flush=True)
def digest(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def run(name,enabled):
    assert not any((DEBUG/m).exists() for m in MARKS), "benchmark already active"
    previous={p.name for p in PERF.iterdir() if p.is_dir()}
    settings=GAME/"ctr_settings.cfg"
    setting_copy=settings.read_bytes() if settings.exists() else None
    for f,txt in MARKS.items():
        (DEBUG/f).write_text(txt,encoding="ascii")
    si=subprocess.STARTUPINFO()
    si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=8
    env=os.environ.copy()
    env["SDL_AUDIODRIVER"]="dummy"
    env["CTR_OCC_ASYNC_QA"]="1" if enabled else "0"
    env["CTR_OCC_ASYNC_VERIFY"]="1" if enabled else "0"
    p=None;t0=time.monotonic()
    try:
        p=subprocess.Popen([str(EXE)],cwd=str(GAME),env=env,
            startupinfo=si,stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        log("RUN_START",name,p.pid,"async",enabled)
        last=0
        while p.poll() is None and time.monotonic()-t0<180:
            time.sleep(.4)
            elapsed=int(time.monotonic()-t0)
            if elapsed//15>last:
                last=elapsed//15
                log("PROGRESS",name,elapsed)
        if p.poll() is None:
            log("TIMEOUT",name)
            p.terminate()
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill()
        log("RUN_EXIT",name,p.poll(),round(time.monotonic()-t0,1))
    finally:
        if p is not None and p.poll() is None:
            p.terminate()
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill()
        for m in MARKS:(DEBUG/m).unlink(missing_ok=True)
        if setting_copy is not None and settings.exists():
            if settings.read_bytes()!=setting_copy:
                settings.write_bytes(setting_copy)
                log("RESTORED original settings bytes")
    fresh=[q for q in PERF.iterdir() if q.is_dir() and q.name not in previous]
    assert fresh, "No perf trace "+name
    sess=max(fresh,key=lambda q:q.stat().st_mtime)
    runtime=(sess/"runtime.log").read_text(encoding="utf-8",errors="replace")
    events=[line for line in runtime.splitlines() if
        "[OCC ASYNC]" in line or "[RACER OCCLUSION]" in line or
        "[PERF TEST] RESULT" in line or "PARITY MISMATCH" in line]
    for line in events[-30:]:log("EVENT",name,line[:290])
    if enabled:
        assert "[OCC ASYNC] opt-in=1 verify=1" in runtime,"QA did not turn on"
        assert "[OCC ASYNC] READY" in runtime,"Cache was never completed/consumed"
        assert "PARITY MISMATCH" not in runtime,"cache invalid: parity failure"
    else:
        assert "[OCC ASYNC] opt-in=0" in runtime
    assert "[PERF TEST] RESULT frames=5000" in runtime
    samples=[]
    with (sess/"frame_times.csv").open(newline="",encoding="utf8",errors="replace") as f:
        for r in csv.DictReader(f):
            if (r.get("level_id")=="13" and
                r.get("game_mode1")=="4194304" and
                r.get("bool_demo_mode")=="1" and
                r.get("loading_stage")=="-1"):
                samples.append(r)
    assert len(samples)>=4900,("Too few stress rows",len(samples))
    mean=lambda col: statistics.fmean(float(q[col]) for q in samples)
    summary={
        "name":name,"frames":len(samples),"session":str(sess),
        "avg_ms":round(mean("total_ms"),5),
        "fps":round(1000/mean("total_ms"),2),
        "p95_ms":round(sorted(float(q["total_ms"]) for q in samples)[int(.95*(len(samples)-1))],4),
        "geometry_ms":round(mean("mainframe_level_geometry_ms"),5),
        "instances_ms":round(mean("mainframe_execute_instances_ms"),5),
        "render_submit_ms":round(mean("render_submit_ms"),5),
        "triangles":round(mean("triangles"),2),
        "draw_calls":round(mean("draw_calls"),2),
        "events":events
    }
    (QA/(name+"_summary.json")).write_text(json.dumps(summary,indent=2),encoding="utf8")
    log("SUMMARY",json.dumps({k:v for k,v in summary.items() if k!="events"}))
    return summary
def main():
    assert BUILD.is_file() and BUILD.stat().st_size>20_000_000
    assert not any((DEBUG/m).exists() for m in MARKS)
    proc=subprocess.run(["powershell","-NoProfile","-Command",
       "@(Get-Process -Name 'ctr-native','ctr_native','ctr-native_async_occ_qa_20261011' -ErrorAction SilentlyContinue).Count"],
       capture_output=True,text=True)
    assert proc.stdout.strip()=="0", "Game is already running: don't interfere"
    if EXE.exists():raise RuntimeError("QA executable exists; do not overwrite")
    shutil.copy2(BUILD,EXE)
    log("BINARY_SHA",digest(EXE))
    off=run("async_off",False)
    on=run("async_on_verified",True)
    log("AB_FPS",off["fps"],on["fps"],
        "delta_percent",round(100*(on["fps"]/off["fps"]-1),2))
    log("ASYNCHRONOUS_EXPERIMENT_COMPLETED_USER_GAME_UNCHANGED")
if __name__=="__main__":main()
