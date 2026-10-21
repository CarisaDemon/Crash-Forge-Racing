"""BSP background visibility CPU workers A/B for Crash Forge Racing x86.

Runs QA-only executable without changing the installed game, launcher or repo.
Each side gets exactly 5000 measured Oxide Station 8-bot frames; input untouched.
Uses a versioned camera snapshot and verifies first 10000 + periodic values.
"""
from pathlib import Path
import subprocess,os,time,hashlib,shutil,csv,statistics,json,re
R=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
G=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music")
B=R/"build"/"ctr_native.exe"
X=G/"ctr-native_bsp_thread_qa_20261011.exe"
D=G/"debug"
P=D/"perf"
OUT=R/"tests"/"bsp_threads_20261011"
MARKS={"perf.autorun":"","perf.exit_after_stress":"","perf.stop_after_frames":"5000\n"}
OUT.mkdir(parents=True,exist_ok=True)
def log(*args):print(*args,flush=True)
def sha(path):
 with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def measure(name,enabled):
    assert not any((D/k).exists() for k in MARKS), "Existing benchmark markers"
    prev={p.name for p in P.iterdir() if p.is_dir()}
    settings=G/"ctr_settings.cfg"
    settingsBytes=settings.read_bytes() if settings.is_file() else None
    for marker,text in MARKS.items():
        (D/marker).write_text(text,encoding="ascii")
    si=subprocess.STARTUPINFO()
    si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=8
    env=os.environ.copy()
    env["SDL_AUDIODRIVER"]="dummy"
    env["CTR_OCC_ASYNC_QA"]="0"
    env["CTR_BSP_WORKERS_QA"]="1" if enabled else "0"
    env["CTR_BSP_VERIFY_QA"]="1" if enabled else "0"
    proc=None
    try:
        proc=subprocess.Popen([str(X)],cwd=str(G),env=env,
              startupinfo=si,stdin=subprocess.DEVNULL,
              stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        log("TEST_BEGIN",name,proc.pid)
        begin=time.monotonic();last=0
        while proc.poll() is None and time.monotonic()-begin<180:
            time.sleep(.45)
            elapsed=int(time.monotonic()-begin)
            if elapsed//15>last:
                last=elapsed//15
                log("TEST_PROGRESS",name,elapsed,"seconds")
        if proc.poll() is None:
            log("QA_TIMED_OUT",name,proc.pid)
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:proc.kill()
        log("TEST_EXIT",name,proc.poll())
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:proc.kill()
        for k in MARKS:(D/k).unlink(missing_ok=True)
        if settingsBytes is not None and settings.is_file() and settings.read_bytes()!=settingsBytes:
            settings.write_bytes(settingsBytes)
            log("RESTORED_USER_SETTINGS_BYTES")
    sessions=[p for p in P.iterdir() if p.is_dir() and p.name not in prev]
    assert sessions, "No benchmark results"
    sess=max(sessions,key=lambda p:p.stat().st_mtime)
    runtime=(sess/"runtime.log").read_text(encoding="utf8",errors="replace")
    events=[l for l in runtime.splitlines() if "[BSP THREAD QA]" in l or
            "[PERF TEST] RESULT" in l or "PARITY MISMATCH" in l]
    for event in events[-18:]:log("QA_EVENT",name,event[:280])
    assert "[PERF TEST] RESULT frames=5000" in runtime, "No finished 5000-frame run"
    expected=f"[BSP THREAD QA] optin={int(enabled)} verify={int(enabled)}"
    assert expected in runtime, ("Wrong worker toggle",expected)
    if enabled:
        assert "[BSP THREAD QA] snapshot level=13" in runtime, "No copied terrain BSP"
        assert "PARITY MISMATCH" not in runtime,"Worker visibility mismatch: DO NOT KEEP"
        stats=[(int(a),int(b),int(c)) for a,b,c in re.findall(
            r"readyFrames=(\d+) fallbackFrames=(\d+) hits=(\d+)",runtime)]
        assert stats, "Worker missing utilization stats"
        assert max(x[0] for x in stats)>200, "Worker results almost never ready"
        assert max(x[2] for x in stats)>5000, "BSP worker outputs never consumed"
    rows=[]
    with (sess/"frame_times.csv").open(encoding="utf8",errors="replace",newline="") as f:
        for row in csv.DictReader(f):
            if (row.get("level_id")=="13" and row.get("game_mode1")=="4194304" and
                row.get("bool_demo_mode")=="1" and row.get("loading_stage")=="-1"):
                rows.append(row)
    assert len(rows)>4900,len(rows)
    mean=lambda col:statistics.fmean(float(r[col]) for r in rows)
    result={"name":name,"frames":len(rows),"session":sess.name,
        "avg_frame_ms":round(mean("total_ms"),4),
        "p95_ms":round(sorted(float(r["total_ms"]) for r in rows)[int(.95*(len(rows)-1))],4),
        "p99_ms":round(sorted(float(r["total_ms"]) for r in rows)[int(.99*(len(rows)-1))],4),
        "fps":round(1000/mean("total_ms"),2),
        "level_geometry_ms":round(mean("mainframe_level_geometry_ms"),4),
        "bsp_renderlists_ms":round(mean("level_renderlists_ms"),4),
        "instances_ms":round(mean("mainframe_execute_instances_ms"),4),
        "draw_calls":round(mean("draw_calls"),2),
        "triangles":round(mean("triangles"),2),
        "events":events}
    (OUT/(name+".json")).write_text(json.dumps(result,indent=2),encoding="utf8")
    log("RUN_SUMMARY",json.dumps({k:v for k,v in result.items() if k!="events"}))
    return result
if __name__=="__main__":
    assert B.is_file() and B.stat().st_size>20000000
    assert not X.exists(), "Existing QA binary"
    check=subprocess.run(["powershell","-NoProfile","-Command",
        "@(Get-Process -Name 'ctr-native','ctr_native','ctr-native_bsp_thread_qa_20261011' -ErrorAction SilentlyContinue).Count"],
        text=True,capture_output=True)
    assert check.stdout.strip()=="0", ("Game in use",check.stdout)
    shutil.copy2(B,X)
    log("QA_SHA256",sha(X))
    a=measure("baseline_mainthread",False)
    b=measure("bsp_worker_verified",True)
    percent=100*(b["fps"]/a["fps"]-1)
    result={"fps_gain_percent":round(percent,2),"baseline":a["fps"],
        "threaded":b["fps"],"geom_ms_delta":
        round(b["level_geometry_ms"]-a["level_geometry_ms"],4),
        "renderlists_ms_delta":
        round(b["bsp_renderlists_ms"]-a["bsp_renderlists_ms"],4),
        "draw_calls_delta":round(b["draw_calls"]-a["draw_calls"],2)}
    (OUT/"RESULT_AB.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    log("BSP_THREAD_AB_RESULT",json.dumps(result))
