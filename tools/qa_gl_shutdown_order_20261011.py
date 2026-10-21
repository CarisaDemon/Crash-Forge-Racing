"""Crash Forge: Racing native_GL_shutdown regression test (Win32 x86).
Runs stress to completion in isolated QA executable, checks exit code 0.
No controller/mouse interaction, no user EXE replacement, original settings restored.
"""
from pathlib import Path
import subprocess,os,time,shutil,hashlib,json,re
R=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
G=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music")
B=R/"build_fast"/"ctr_native.exe"
MAIN=G/"ctr-native.exe"
X=G/"ctr-native_gl_shutdown_qa_20261011.exe"
D=G/"debug";P=D/"perf"
OUT=R/"tests"/"gl_shutdown_order_20261011"
OUT.mkdir(parents=True,exist_ok=True)
MARK={"perf.autorun":"","perf.exit_after_stress":"","perf.stop_after_frames":"5000\n"}
SET=G/"ctr_settings.cfg"
def say(*a):print(*a,flush=True)
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def user_game_running():
    o=subprocess.run(["tasklist","/FI","IMAGENAME eq ctr-native.exe","/FO","CSV","/NH"],
        capture_output=True,text=True,timeout=8)
    return o.returncode!=0 or '"ctr-native.exe"' in o.stdout.lower()
if __name__=="__main__":
    assert B.exists() and B.stat().st_size>20000000
    assert not X.exists() and not user_game_running()
    assert not any((D/n).exists() for n in MARK)
    settings0=SET.read_bytes()
    hash0=sha(MAIN)
    before={p.name for p in P.iterdir() if p.is_dir()}
    shutil.copy2(B,X)
    say("EXPERIMENTAL_EXE_SHA256",sha(X))
    env=os.environ.copy();env["SDL_AUDIODRIVER"]="dummy"
    si=subprocess.STARTUPINFO()
    si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=8
    proc=None;code=None;t0=time.monotonic()
    try:
        for n,data in MARK.items():(D/n).write_text(data,encoding="ascii")
        proc=subprocess.Popen([str(X)],cwd=str(G),env=env,
                              stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL,startupinfo=si)
        say("GL_SHUTDOWN_TEST_PID",proc.pid)
        k=0
        while proc.poll() is None and time.monotonic()-t0<140:
            time.sleep(.55)
            sec=int(time.monotonic()-t0)
            if sec//15>k:
                k=sec//15
                say("GL_SHUTDOWN_TEST_PROGRESS_SEC",sec)
                if user_game_running():raise RuntimeError("User game opened; abort QA")
        if proc.poll() is None:raise RuntimeError("test timed out")
        code=proc.returncode
        say("GL_SHUTDOWN_TEST_EXIT",hex(code & 0xffffffff),
            "ELAPSED",round(time.monotonic()-t0,1))
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:proc.kill()
        for n in MARK:(D/n).unlink(missing_ok=True)
        if SET.read_bytes()!=settings0:
            SET.write_bytes(settings0)
            say("ORIGINAL_SETTINGS_RESTORED")
        if X.is_file():
            try:X.unlink();say("EXPERIMENT_BINARY_REMOVED")
            except PermissionError:say("QA_EXE_LOCKED")
        say("MAIN_EXE_UNCHANGED",sha(MAIN)==hash0)
        say("SETTINGS_IDENTICAL",SET.read_bytes()==settings0)
    sessions=[p for p in P.iterdir() if p.is_dir() and p.name not in before]
    assert sessions
    session=max(sessions,key=lambda p:p.stat().st_mtime)
    text=(session/"runtime.log").read_text(encoding="utf8",errors="replace")
    results=re.findall(r"\[PERF TEST\] RESULT frames=5000[^\r\n]*",text)
    data={"session":session.name,"windows_exit_code":hex(code & 0xffffffff),
          "completed_5000_frames":bool(results),"stress_result":results[-1] if results else "",
          "clean_program_exit":code==0,
          "main_exe_unmodified":sha(MAIN)==hash0,
          "settings_restored":SET.read_bytes()==settings0}
    (OUT/"RESULT.json").write_text(json.dumps(data,indent=2),encoding="utf8")
    say("FINAL_QA_RESULT",json.dumps(data))
    if not results or code!=0:raise SystemExit(2)
