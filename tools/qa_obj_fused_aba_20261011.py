"""OBJ B3 fused-metadata QA A/B/A, same 32-bit no-LTO EXE; all user files protected.
Records ONLY 5000-frame stress measurements, no model/graphics settings changed.
"""
from pathlib import Path
import subprocess,os,time,hashlib,shutil,re,csv,statistics,json
R=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
G=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music")
EXE=R/"build_fast"/"ctr_native.exe"
QA=G/"ctr-native_obj_fused_qa_20261011.exe"
D=G/"debug"; P=D/"perf"
OUT=R/"tests"/"obj_fused_20261011";OUT.mkdir(parents=True,exist_ok=True)
MARKS={"perf.autorun":"","perf.exit_after_stress":"","perf.stop_after_frames":"5000\n"}
SEQ=[("original_A",0),("fused_B3",1),("original_A2",0)]
def talk(*x):print(*x,flush=True)
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def is_user_game_running():
    q=subprocess.run(["tasklist","/FI","IMAGENAME eq ctr-native.exe",
                      "/FO","CSV","/NH"],capture_output=True,text=True,timeout=8)
    return '"ctr-native.exe"' in q.stdout.lower()
def run(name,mode):
    if is_user_game_running():raise RuntimeError("user is playing the main game")
    assert not any((D/f).exists() for f in MARKS)
    seen={p.name for p in P.iterdir() if p.is_dir()}
    settings=G/"ctr_settings.cfg"
    settings_bytes=settings.read_bytes() if settings.exists() else None
    for f,v in MARKS.items(): (D/f).write_text(v,encoding="ascii")
    si=subprocess.STARTUPINFO()
    si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=8
    env=os.environ.copy()
    env["SDL_AUDIODRIVER"]="dummy"
    env["CTR_QA_OBJ_FUSED_META"]=str(mode)
    p=None;started=time.monotonic();last=0
    try:
        p=subprocess.Popen([str(QA)],cwd=str(G),env=env,startupinfo=si,
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL)
        talk("START",name,"PID",p.pid)
        while p.poll() is None and time.monotonic()-started<220:
            time.sleep(.5)
            sec=int(time.monotonic()-started)
            if sec//20>last:
                last=sec//20;talk("PROGRESS",name,sec)
                if is_user_game_running():raise RuntimeError("user game started; aborted")
        if p.poll() is None:raise RuntimeError(name+" timed out")
        talk("STOP",name,"EXIT",hex(p.returncode&0xffffffff))
    finally:
        if p and p.poll() is None:
            p.terminate()
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill()
        for f in MARKS:(D/f).unlink(missing_ok=True)
        if settings_bytes is not None and settings.exists() and settings.read_bytes()!=settings_bytes:
            settings.write_bytes(settings_bytes)
            talk("RESTORED_SETTINGS")
    new=[p for p in P.iterdir() if p.is_dir() and p.name not in seen]
    assert new,"no perf recording"
    session=max(new,key=lambda p:p.stat().st_mtime)
    log=(session/"runtime.log").read_text(encoding="utf8",errors="replace")
    m=re.findall(r"\[PERF TEST\] RESULT frames=5000[^\r\n]+",log)
    assert m,"no completed stress 5000 frames"
    if mode:
        assert "[OBJ FUSED META QA] enabled for stress only" in log
    else:
        assert "[OBJ FUSED META QA]" not in log
    columns=("total_ms","work_ms","mainframe_level_geometry_ms",
       "level_draw_ovr_ms","mainframe_execute_instances_ms","render_submit_ms",
       "draw_otag_parse_ms","swap_window_ms","gpu_frame_ms_latest",
       "draw_calls","triangles")
    measures={k:[] for k in columns}
    with (session/"frame_times.csv").open(encoding="utf8",newline="",errors="replace") as f:
        for row in csv.DictReader(f):
            if not all(row[k]==v for k,v in
                (("level_id","13"),("game_mode1","4194304"),
                ("bool_demo_mode","1"),("loading_stage","-1"))):
                continue
            for k in columns:measures[k].append(float(row[k]))
    n=len(measures["total_ms"])
    assert 4990<=n<=5050,n
    report={"mode":mode,"name":name,"perf_session":session.name,
            "frames":n,"frame_result":m[-1]}
    for k,v in measures.items():
        report[k+"_mean"]=round(statistics.fmean(v),5)
        report[k+"_p95"]=round(sorted(v)[int((n-1)*.95)],5)
        report[k+"_p99"]=round(sorted(v)[int((n-1)*.99)],5)
    report["fps"]=round(1000/report["total_ms_mean"],2)
    report["obj_logs"]=[x for x in log.splitlines() if "[OBJ FUSED META QA]" in x][-8:]
    (OUT/(name+".json")).write_text(json.dumps(report,indent=2),encoding="utf8")
    talk("SUMMARY",name,"fps",report["fps"],
         "geometry",report["mainframe_level_geometry_ms_mean"],
         "p95",report["total_ms_p95"],"p99",report["total_ms_p99"],
         "draws",report["draw_calls_mean"],"triangles",report["triangles_mean"],
         "obj_logs",report["obj_logs"])
    return report
if __name__=="__main__":
    assert EXE.exists() and EXE.stat().st_size>20000000
    assert not QA.exists() and not is_user_game_running()
    shutil.copy2(EXE,QA)
    talk("QA_EXE_SHA256",sha(QA))
    reports=[]
    try:
        for name,mode in SEQ:reports.append(run(name,mode))
    finally:
        for f in MARKS:(D/f).unlink(missing_ok=True)
        try:QA.unlink();talk("QA_EXECUTABLE_CLEANED")
        except PermissionError:talk("QA_EXECUTABLE_COULD_NOT_BE_REMOVED")
    base=statistics.fmean((reports[0]["fps"],reports[2]["fps"]))
    gain=reports[1]["fps"]/base-1
    talk("FINAL_COMPARISON_BASE_FPS",round(base,2),
         "OBJ_FUSED_FPS",reports[1]["fps"],"CHANGE_PCT",round(100*gain,2))
    (OUT/"results.json").write_text(json.dumps(reports,indent=2),encoding="utf8")
