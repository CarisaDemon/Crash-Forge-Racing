"""Run exactly the same autonomous 8-bot physics clock at 30 and 200 host FPS.

Uses a QA exe side-by-side; leaves ctr-native.exe untouched.
Never sends keys or pointer input; does not activate the game window.
Preserves user config as bytes and does not change game save files.
"""
from pathlib import Path
import csv, os, subprocess, sys, time, statistics, shutil
from collections import defaultdict
ROOT=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
GAME=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music")
MARK=GAME/"debug"
EXE=GAME/"ctr-native_physics_speed_qa_20261011.exe"
SOURCE=ROOT/"build"/"ctr_native.exe"
SETTINGS=GAME/"ctr_settings.cfg"
SENTINEL=["perf.autorun","perf.exit_after_stress","perf.stop_after_frames","physics_speed_trace.enable"]
def msg(*items): print(*items,flush=True)
def run(cap:int,frames:int):
    if any((MARK/name).exists() for name in SENTINEL):
        raise RuntimeError("Existing benchmark marker; refusing to overlap with another test")
    for name,content in {
        "perf.autorun":"","perf.exit_after_stress":"",
        "perf.stop_after_frames":str(frames)+"\n",
        "physics_speed_trace.enable":"1\n"}.items():
        (MARK/name).write_text(content,encoding="ascii")
    before=SETTINGS.read_bytes() if SETTINGS.exists() else b""
    trace=MARK/f"physics_speed_{cap}.csv"
    trace.unlink(missing_ok=True)
    si=subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=8
    env=os.environ.copy()
    env["SDL_AUDIODRIVER"]="dummy"
    env["CTR_PHYSICS_QA_CAP"]=str(cap)
    p=None
    try:
        p=subprocess.Popen([str(EXE)],cwd=str(GAME),env=env,startupinfo=si)
        msg(f"BENCH_BEGIN cap={cap} pid={p.pid} target_frames={frames} input_untouched=yes audio_muted=yes")
        start=time.monotonic()
        last_progress=0
        while p.poll() is None and time.monotonic()-start<150:
            elapsed=time.monotonic()-start
            if int(elapsed)//10>last_progress:
                last_progress=int(elapsed)//10
                msg(f"CAP_{cap} elapsed_s={elapsed:.1f}")
            time.sleep(.4)
        if p.poll() is None:
            msg("BENCH_TIMEOUT",cap,"terminate_only_own_pid",p.pid)
            p.terminate()
            try:p.wait(timeout=7)
            except subprocess.TimeoutExpired:p.kill()
        msg(f"BENCH_EXIT cap={cap} exit={p.poll()} duration_s={time.monotonic()-start:.1f}")
    finally:
        if p is not None and p.poll() is None:
            p.terminate();p.wait(timeout=7)
        for name in SENTINEL: (MARK/name).unlink(missing_ok=True)
    after=SETTINGS.read_bytes() if SETTINGS.exists() else b""
    if after!=before:
        SETTINGS.write_bytes(before)
        msg("NOTE: benchmark shutdown modified settings; original bytes restored")
    if not trace.exists() or trace.stat().st_size<1000:
        raise RuntimeError(f"No speed trace for {cap} FPS")
    rows=list(csv.DictReader(trace.open(encoding="utf-8",errors="replace",newline="")))
    rows=[r for r in rows if int(r["level"])==13]
    bydriver=defaultdict(list)
    for r in rows:bydriver[int(r["driver"])].append(r)
    msg("SPEED_TRACE",cap,"rows",len(rows),"drivers",len(bydriver))
    for k,allrows in sorted(bydriver.items()):
        first_tick=int(allrows[0]["tick"])
        # 30-second logical interval maximum, skip warm-up if possible
        selected=[r for r in allrows if 15<=int(r["tick"])-first_tick<=615]
        if len(selected)<30:selected=allrows
        if not selected:continue
        speeds=[int(r["speed"]) for r in selected]
        approx=[int(r["approx"]) for r in selected]
        bases=[int(r["base"]) for r in selected]
        pos=[]
        for r in selected:
            x=(int(r["px"])-int(r["prevx"]))/256
            z=(int(r["pz"])-int(r["prevz"]))/256
            pos.append((x*x+z*z)**.5)
        reserve=[int(r["reserves"]) for r in selected]
        q=[int(r["class"]) for r in selected]
        msg("DRIVER",k,"cap",cap,"count",len(speeds),
            "speedAvg",round(statistics.mean(speeds),3),
            "speedMax",max(speeds),
            "approxAvg",round(statistics.mean(approx),3),
            "baseAvg",round(statistics.mean(bases),3),
            "distancePerTick",round(statistics.mean(pos),4),
            "classStats",sorted(set(q)),
            "reservesAvg",round(statistics.mean(reserve),2))
    return {k:[int(r["speed"]) for r in v] for k,v in bydriver.items()}
def main():
    assert SOURCE.exists() and SOURCE.stat().st_size>10000000,"Build missing, do not launch"
    if not EXE.exists() or SOURCE.stat().st_mtime>EXE.stat().st_mtime:
        shutil.copy2(SOURCE,EXE)
    assert not any((MARK/name).exists() for name in SENTINEL),"Benchmark already underway"
    run(30,900)
    run(200,5700)
    msg("PHYSICS_SPEED_QA_DONE")
if __name__=="__main__":main()
