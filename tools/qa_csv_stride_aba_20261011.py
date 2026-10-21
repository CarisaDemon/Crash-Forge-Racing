"""Five-thousand frame unattended test for profiler CSV formatting overhead.
Run same QA EXE with original every-frame CSV vs 1-of-10, then original again.
Writes complete stress summaries even if sparse CSV skips individual rows.
Does not touch player's EXE/mods/launcher. Restores QA files/settings.
"""
from pathlib import Path
import subprocess,os,time,hashlib,shutil,re,csv,statistics,json
R=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
G=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music")
SRC=R/"build"/"ctr_native.exe"
QA=G/"ctr-native_csv_stride_qa_20261011.exe"
D=G/"debug"; P=D/"perf"
OUT=R/"tests"/"csv_stride_20261011"
OUT.mkdir(exist_ok=True,parents=True)
MARKS={"perf.autorun":"","perf.exit_after_stress":"","perf.stop_after_frames":"5000\n"}
RUNS=[("baseline_a",1),("sparse_10",10),("baseline_b",1)]
def say(*args): print(*args,flush=True)
def sha(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def user_game_running():
    r=subprocess.run(["tasklist","/FI","IMAGENAME eq ctr-native.exe",
                      "/FO","CSV","/NH"],capture_output=True,text=True,timeout=8)
    return '"ctr-native.exe"' in r.stdout.lower()
def run(label,stride):
    if user_game_running(): raise RuntimeError("user opened game")
    assert not any((D/f).exists() for f in MARKS)
    before={p.name for p in P.iterdir() if p.is_dir()}
    settings=G/"ctr_settings.cfg"
    original=settings.read_bytes() if settings.is_file() else None
    for f,v in MARKS.items(): (D/f).write_text(v,encoding="ascii")
    si=subprocess.STARTUPINFO()
    si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=8
    env=os.environ.copy()
    env["SDL_AUDIODRIVER"]="dummy"
    env["CTR_PERF_CSV_STRIDE_QA"]=str(stride)
    p=None;t0=time.monotonic()
    try:
        p=subprocess.Popen([str(QA)],cwd=str(G),env=env,startupinfo=si,
                  stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                  stderr=subprocess.DEVNULL)
        say("BEGIN",label,"PID",p.pid)
        last=0
        while p.poll() is None and time.monotonic()-t0<160:
            time.sleep(.5)
            now=int(time.monotonic()-t0)
            if now//20>last:
                last=now//20
                say("PROGRESS",label,now)
                if user_game_running():raise RuntimeError("user game opened; stop")
        if p.poll() is None:raise RuntimeError("QA timeout")
        say("END",label,"exit",hex(p.returncode&0xffffffff),
            "duration",round(time.monotonic()-t0,2))
    finally:
        if p is not None and p.poll() is None:
            p.terminate()
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill()
        for f in MARKS:(D/f).unlink(missing_ok=True)
        if original is not None and settings.exists() and settings.read_bytes()!=original:
            settings.write_bytes(original)
            say("SETTINGS_RESTORED")
    sessions=[p for p in P.iterdir() if p.is_dir() and p.name not in before]
    assert sessions
    sess=max(sessions,key=lambda x:x.stat().st_mtime)
    runtime=(sess/"runtime.log").read_text(encoding="utf8",errors="replace")
    results=re.findall(r"\[PERF TEST\] RESULT frames=5000[^\r\n]+",runtime)
    assert results,label+": incomplete stress test"
    assert f"[PERF CSV QA] detailed frame CSV stride={stride}" in runtime
    values=re.search(
      r"avg=([\d.]+)ms work=([\d.]+)ms fps=([\d.]+) instances=([\d.]+)ms "
      r"geometry=([\d.]+)ms submit=([\d.]+)ms swap=([\d.]+)ms "
      r"vram=([\d.]+)ms draws=([\d.]+) triangles=([\d.]+)",results[-1])
    assert values,(label,results[-1])
    with (sess/"frame_times.csv").open("rb") as f:
        csvrows=sum(1 for _ in f)-1
    d={key:float(v) for key,v in zip(
        ["avg_ms","work_ms","fps","instances_ms","geometry_ms",
        "submit_ms","swap_ms","vram_ms","draws","triangles"],values.groups())}
    d.update({"label":label,"csv_stride":stride,"frame_csv_rows":csvrows,
              "session":sess.name,"completed_result":results[-1]})
    if stride==1:assert csvrows>5000
    else:assert csvrows>=450
    say("SUMMARY",json.dumps(d))
    (OUT/(label+".json")).write_text(json.dumps(d,indent=2),encoding="utf8")
    return d
def main():
    assert SRC.is_file() and SRC.stat().st_size>20000000
    assert not QA.exists()
    assert not user_game_running()
    shutil.copy2(SRC,QA)
    say("QA_SHA256",sha(QA))
    all_results=[]
    try:
        for label,stride in RUNS:all_results.append(run(label,stride))
    finally:
        for f in MARKS:(D/f).unlink(missing_ok=True)
        try:
            QA.unlink()
            say("CLEANED_QA_BINARY")
        except FileNotFoundError:pass
        except PermissionError:say("QA_BINARY_LOCKED")
    (OUT/"AB_RESULTS.json").write_text(json.dumps(all_results,indent=2),encoding="utf8")
    normal=statistics.fmean([all_results[0]["fps"],all_results[2]["fps"]])
    sparse=all_results[1]["fps"]
    say("BENCH_DELTA_FPS",normal,sparse,"relative_pct",round(100*(sparse/normal-1),2))
if __name__=="__main__":main()
