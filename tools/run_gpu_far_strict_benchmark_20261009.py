"""Strict PS1 FULL_DYNAMIC far low quad replacement QA. Never keyboard or mouse."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image, ImageDraw
import time
game=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
d=game/'debug';exe='ctr_native_gpu_far_strict_20261009.exe'
flags={
    'level_pc_gpu_far_low_quad_qa.enable':'1',
    'level_pc_gpu_far_low_direct_stress.enable':'1',
    'level_pc_material_preview.enable':'1',
    'level_pc_gpu_depth_stress.enable':'1',
    'level_pc_gpu_draw_early_stress.enable':'1',
    'level_pc_snapshot.enable':'1',
    'level_pc_snapshot_series.enable':'1',
}
paths=[d/x for x in flags]
assert (game/exe).exists(),'Test exe missing'
assert not any(x.exists() for x in paths),'Existing QA flags detected'
assert not (d/'level_pc_gpu_replace_stress.txt').exists()
assert not (d/'level_pc_depth_interop_stress.enable').exists()
sessions={x.name for x in (d/'perf').iterdir() if x.is_dir()}
started=time.time()
try:
    for k,v in flags.items():(d/k).write_text(v,encoding='ascii')
    print('FAR_STRICT_BEGIN',time.strftime('%H:%M:%S'),flush=True)
    bench(exe,5000)
    found=[x for x in (d/'perf').iterdir() if x.is_dir() and x.name not in sessions]
    assert found,'No new session'
    session=max(found,key=lambda p:p.stat().st_mtime)
    lines=(session/'runtime.log').read_text(encoding='utf8',errors='replace').splitlines()
    perf=[x for x in lines if '[PERF TEST] RESULT frames=5000' in x]
    assert perf,'Incomplete run'
    print('FAR_STRICT_SESSION',session.name,flush=True)
    print('FAR_STRICT_RESULT',perf[-1],flush=True)
    for keyword in ('far-LOD GT4','one full low-detail quad','preview path=multidraw'):
        for line in [x for x in lines if keyword in x][-3:]:
            print('STRICT_LOG',line,flush=True)
    canvas=Image.new('RGB',(1620,720));draw=ImageDraw.Draw(canvas)
    for i,frame in enumerate((240,800,1500,2500,3800)):
        file=d/f'level_pc_series_after_{frame:04d}.ppm'
        assert file.exists() and file.stat().st_mtime>=started-2,'Stale or missing image '+str(file)
        im=Image.open(file).convert('RGB')
        im.thumbnail((540,330))
        x=i%3*540;y=i//3*360
        canvas.paste(im,(x,y+18))
        draw.text((x+6,y+4),f'FAR LOW STRICT frame={frame}',fill='white')
    pic=d/'pc_gpu_far_strict_20261009.jpg'
    canvas.save(pic,quality=83)
    print('FAR_STRICT_IMAGE',pic,flush=True)
finally:
    for file in paths:file.unlink(missing_ok=True)
    print('FAR_STRICT_MARKERS_CLEANED',flush=True)
