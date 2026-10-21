"""Crash Forge experimental rendered-block cull stress A/B.
Checks actual GPU draw calls, triangle counts, fps and the skip candidates.
All output isolated, USER game assets/settings/EXE unchanged.
"""
from pathlib import Path
import os,subprocess,time,shutil,hashlib,csv,statistics,json,re
R=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
G=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music")
DBG=G/"debug"; PERF=DBG/"perf"; SRC=R/"build"/"ctr_native.exe"
QA=G/"ctr-native_rendered_cull_qa_20261011.exe"
OUT=R/"tests"/"rendered_cull_20261011"
MARKS={"perf.autorun":"","perf.exit_after_stress":"","perf.stop_after_frames":"5000\n"}
OUT.mkdir(parents=True,exist_ok=True)
def log(*x):print(*x,flush=True)
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def game_running():
    proc=subprocess.run(["tasklist","/FI","IMAGENAME eq ctr-native.exe","/FO","CSV","/NH"],
        capture_output=True,text=True,timeout=7)
    return '"ctr-native.exe"' in proc.stdout.lower()
def stats(s,mode):
    runtime=(s/"runtime.log").read_text(encoding="utf8",errors="replace")
    result=re.findall(r"\[PERF TEST\] RESULT frames=5000[^\n]+",runtime)
    if not result:raise RuntimeError("Stress test did not complete")
    rows=[]
    with (s/"frame_times.csv").open(encoding="utf8",newline="",errors="replace") as f:
        for r in csv.DictReader(f):
            if all(r.get(k)==v for k,v in (
                ("level_id","13"),("game_mode1","4194304"),
                ("bool_demo_mode","1"),("loading_stage","-1"))):
                rows.append(r)
    assert len(rows)>=4900,len(rows)
    sample=lambda k:[float(r[k]) for r in rows]
    mean=lambda k:statistics.fmean(sample(k))
    p95=lambda k:sorted(sample(k))[int(.95*(len(rows)-1))]
    events=[line for line in runtime.splitlines() if "[LEVEL CULL QA]" in line]
    summary={"mode":mode,"session":s.name,"frames":len(rows),
        "fps":round(1000/mean("total_ms"),2),
        "avg_ms":round(mean("total_ms"),4),
        "p95_ms":round(p95("total_ms"),4),
        "geometry_ms":round(mean("mainframe_level_geometry_ms"),4),
        "instances_ms":round(mean("mainframe_execute_instances_ms"),4),
        "submit_ms":round(mean("render_submit_ms"),4),
        "swap_ms":round(mean("swap_window_ms"),4),
        "gpu_ms":round(mean("gpu_frame_ms_latest"),4),
        "draw_calls":round(mean("draw_calls"),2),
        "triangles":round(mean("triangles"),2),
        "events":events}
    if mode==1:
        assert any("cullling mode=1" in e for e in events),"QA cull not initialized"
        assert not any("MISMATCH" in e for e in events),events
    log("SUMMARY",json.dumps(summary))
    (OUT/(("cull" if mode else "normal")+".json")).write_text(json.dumps(summary,indent=2),encoding="utf8")
    return summary
def run(mode):
    label="cull" if mode else "normal"
    if game_running():raise RuntimeError("USER GAME STARTED, STOP BENCH")
    before={p.name for p in PERF.iterdir() if p.is_dir()}
    assert not any((DBG/f).exists() for f in MARKS)
    settings=G/"ctr_settings.cfg"
    old=settings.read_bytes() if settings.is_file() else None
    for f,x in MARKS.items(): (DBG/f).write_text(x,encoding="ascii")
    env=os.environ.copy()
    env["SDL_AUDIODRIVER"]="dummy"
    env["CTR_QA_LEVEL_RENDERED_CULL"]=str(mode)
    si=subprocess.STARTUPINFO();si.dwFlags|=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=8
    p=None
    t0=time.monotonic()
    try:
        p=subprocess.Popen([str(QA)],cwd=str(G),env=env,startupinfo=si,
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        log("START",label,"PID",p.pid)
        last=0
        while p.poll() is None and time.monotonic()-t0<180:
            time.sleep(.5)
            seconds=int(time.monotonic()-t0)
            if seconds//15>last:
                last=seconds//15
                log("PROGRESS",label,seconds)
                if game_running():raise RuntimeError("user game started")
        if p.poll() is None:raise RuntimeError("QA timeout")
        log("EXIT",label,hex(p.returncode&0xffffffff))
    finally:
        if p and p.poll() is None:
            p.terminate()
            try:p.wait(timeout=4)
            except subprocess.TimeoutExpired:p.kill()
        for f in MARKS:(DBG/f).unlink(missing_ok=True)
        if old is not None and settings.exists() and old!=settings.read_bytes():
            settings.write_bytes(old)
    dirs=[s for s in PERF.iterdir() if s.is_dir() and s.name not in before]
    assert dirs,label+" missing perf session"
    return stats(max(dirs,key=lambda s:s.stat().st_mtime),mode)
if __name__=="__main__":
    assert SRC.is_file() and SRC.stat().st_size>20000000
    assert not QA.exists()
    assert not game_running()
    shutil.copy2(SRC,QA)
    log("QA_COPY_SHA",digest(QA))
    try:
        baseline=run(0)
        experiment=run(1)
        log("A_B_RESULT fps",baseline["fps"],experiment["fps"],
            "geometry_ms",baseline["geometry_ms"],experiment["geometry_ms"],
            "draws",baseline["draw_calls"],experiment["draw_calls"])
    finally:
        for f in MARKS:(DBG/f).unlink(missing_ok=True)
        if QA.exists():
            try:QA.unlink();log("REMOVED_QA_EXE")
            except PermissionError:log("QA_EXE_LOCKED")
    log("UNMODIFIED_USER_MAIN_EXE",G/"ctr-native.exe")
