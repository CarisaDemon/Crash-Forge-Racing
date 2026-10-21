"""GL depth and corrected diagonal A/B; game-only screenshots; no desktop input."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image,ImageChops,ImageEnhance
import time,shutil,statistics
GAME=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
DEBUG=GAME/'debug'
EXE='ctr_native_pc_gpu_depthtopo_20261009.exe'
assert (GAME/EXE).exists()
MODE=DEBUG/'level_pc_gpu_replace_stress.txt'
MATERIAL=DEBUG/'level_pc_material_preview.enable'
SNAP=DEBUG/'level_pc_snapshot.enable'
DEPTH=DEBUG/'level_pc_gpu_depth_stress.enable'
MARKS=[MODE,MATERIAL,SNAP,DEPTH]
assert not any(x.exists() for x in MARKS),'Markers already owned by another job'
try:
    for setting in ('no_depth','depth'):
        print('START_GPU_VISUAL_QA',setting,time.strftime('%H:%M:%S'),flush=True)
        MODE.write_text('3\n',encoding='ascii')
        MATERIAL.write_text('1',encoding='ascii')
        SNAP.write_text('1',encoding='ascii')
        if setting=='depth':DEPTH.write_text('1',encoding='ascii')
        before={p.name for p in (DEBUG/'perf').iterdir() if p.is_dir()}
        try:bench(EXE,5000)
        finally:
            for mark in MARKS:mark.unlink(missing_ok=True)
        latest=[p for p in (DEBUG/'perf').iterdir() if p.is_dir() and p.name not in before]
        name=max(latest,key=lambda x:x.stat().st_mtime).name if latest else 'MISSING'
        print('QA_RUN',setting,'PERF_DIR',name,flush=True)
        old=DEBUG/'level_pc_snapshot_before.ppm'
        new=DEBUG/'level_pc_snapshot_after.ppm'
        if not old.exists() or not new.exists():
            print('NO_SNAPSHOT',setting,flush=True)
            continue
        a=Image.open(old).convert('RGB')
        b=Image.open(new).convert('RGB')
        if a.size!=b.size:raise ValueError('Mismatched viewport sizes')
        diff=ImageChops.difference(a,b)
        mask=diff.convert('L').point(lambda v:255 if v>=5 else 0)
        px=mask.histogram()[255]
        print('QA_DIFF',setting,'pixels',px,'pct',round(100*px/(a.width*a.height),2),flush=True)
        w=420;h=round(a.height*w/a.width)
        canvas=Image.new('RGB',(w*3,h))
        for idx,im in enumerate([a,b,ImageEnhance.Contrast(diff).enhance(4)]):
            canvas.paste(im.resize((w,h)),(idx*w,0))
        out=DEBUG/('level_pc_depth_topology_'+setting+'.jpg')
        canvas.save(out,quality=76,optimize=True)
        print('QA_IMAGE',out,'bytes',out.stat().st_size,flush=True)
        shutil.copy2(new,DEBUG/('level_pc_native_after_'+setting+'.ppm'))
finally:
    for mark in MARKS:mark.unlink(missing_ok=True)
    print('ALL_DEPTH_TEST_MARKERS_CLEANED',flush=True)
