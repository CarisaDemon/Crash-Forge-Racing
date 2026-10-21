"""Isolated Opt-In GPU terrain bypass benchmarks; no keyboard/mouse, never main exe.
Mask 0=baseline PS1+same GPU preview, 1=dynamic list/render, 2=4x1 list/render,
3=both. Creates/cleans debug markers itself; limits every run to 5000 measured frames.
"""
from pathlib import Path
from bench_no_focus_20261009 import bench
import time,sys,csv,statistics
GAME=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
DBG=GAME/'debug'
PERF=DBG/'perf'
EXEC='ctr_native_pc_gpu_stress_bypass_20261009.exe'
MASK=DBG/'level_pc_gpu_replace_stress.txt'
MATERIAL=DBG/'level_pc_material_preview.enable'
SNAP=DBG/'level_pc_snapshot.enable'
assert (GAME/EXEC).exists()
assert not any(p.exists() for p in (MASK,MATERIAL,SNAP)), 'Unexpected markers, refusing to alter'
def count(d):
    return len(list(PERF.iterdir()))
try:
    for mode in (0,1,2,3):
        print('GPU_BYPASS_BENCH_MODE',mode,'START',time.strftime('%H:%M:%S'),flush=True)
        last={x.name for x in PERF.iterdir() if x.is_dir()}
        MATERIAL.write_text('1',encoding='ascii')
        if mode:MASK.write_text(str(mode)+'\n',encoding='ascii')
        try:bench(EXEC,5000)
        finally:
            MASK.unlink(missing_ok=True)
            MATERIAL.unlink(missing_ok=True)
        dirs=[x for x in PERF.iterdir() if x.is_dir() and x.name not in last]
        if not dirs:
            print('MODE',mode,'NO_PERF_DIR',flush=True)
            continue
        dest=max(dirs,key=lambda p:p.stat().st_mtime)
        log=dest/'runtime.log'
        lines=log.read_text(encoding='utf8',errors='replace').splitlines() if log.exists() else []
        bypass=[x for x in lines if '[LEVEL PC GPU] stress-only PS1 terrain bypass mask=' in x]
        print('MODE',mode,'PERF_DIR',dest.name,'BYPASS_ACTIVE',bool(bypass),'BYPASS_MARKERS',bypass[:1],flush=True)
        print('MODE',mode,'COMPLETE',time.strftime('%H:%M:%S'),flush=True)
finally:
    for p in (MASK,MATERIAL,SNAP):p.unlink(missing_ok=True)
    print('ALL_EXPERIMENT_MARKERS_CLEANED',flush=True)
