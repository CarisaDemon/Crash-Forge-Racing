from pathlib import Path
import os, subprocess, time, shutil
game=Path(r"C:\Crash Team Racing\Crash Forge Racing game")
debug=game/"debug"
debug.mkdir(exist_ok=True)
exe=game/"ctr-native-primfix-16x-QA-20261011.exe"
log=game/"Crash Team Racing.log"
assert exe.exists()
assert not any((debug/x).exists() for x in ("perf.autorun","perf.stop_after_frames","perf.exit_after_stress")), "Benchmark marker already present"
p=subprocess.run(["powershell","-NoProfile","-Command","@(Get-Process -Name 'ctr-native','ctr_native' -ErrorAction SilentlyContinue).Count"],capture_output=True,text=True)
assert p.stdout.strip()=="0", "CTR already running"
settings=game/"ctr_settings.cfg"
before=settings.read_bytes() if settings.exists() else None
backup=game/"backups"/"madkatzz_primfix16x_log_20261011.log"
backup.parent.mkdir(exist_ok=True)
if log.exists(): shutil.copy2(log,backup)
flags={"perf.autorun":"","perf.stop_after_frames":"5000\n","perf.exit_after_stress":""}
for name,value in flags.items():(debug/name).write_text(value,encoding="ascii")
env=os.environ.copy()
env["SDL_AUDIODRIVER"]="dummy"
startup=subprocess.STARTUPINFO()
startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
startup.wShowWindow=8
proc=None
try:
    proc=subprocess.Popen([str(exe)],cwd=str(game),env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,startupinfo=startup)
    print("QA PID",proc.pid,flush=True)
    start=time.monotonic()
    while proc.poll() is None and time.monotonic()-start<70:
        time.sleep(1)
    if proc.poll() is None:
        print("TIMEOUT",flush=True)
        proc.terminate()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill()
    print("EXIT",proc.poll(),"SECONDS",round(time.monotonic()-start,1),flush=True)
finally:
    if proc is not None and proc.poll() is None:proc.kill()
    for name in flags:(debug/name).unlink(missing_ok=True)
    if before is not None and settings.exists() and settings.read_bytes()!=before:settings.write_bytes(before)
if log.exists():
    lines=log.read_text(errors="replace").splitlines()
    for line in lines:
        if "[PRIMMEM]" in line or "[PERF TEST] RESULT" in line or "MEMPACK native" in line or "GPU link bridge failed" in line:
            print("DIAGNOSTIC",line,flush=True)
print("QA_DONE",flush=True)
