"""LOD3 retry after original ISO restoration. Strict evidence; no desktop input."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image, ImageDraw
import time

GAME=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
DEBUG=GAME/'debug'
PERF=DEBUG/'perf'
EXE='ctr_native_gpu_cull_series_20261009.exe'
MARKERS={
    'level_pc_gpu_replace_stress.txt':'3',
    'level_pc_material_preview.enable':'1',
    'level_pc_gpu_depth_stress.enable':'1',
    'level_pc_gpu_draw_early_stress.enable':'1',
    'level_pc_depth_interop_stress.enable':'1',
    'level_pc_gpu_depth_scale_stress.txt':'2.5',
    'level_pc_texture_lod_index.txt':'3',
    'level_pc_snapshot.enable':'1',
    'level_pc_snapshot_series.enable':'1',
}
flags=[DEBUG/name for name in MARKERS]
extra=[DEBUG/name for name in ('perf.autorun','perf.exit_after_stress','perf.stop_after_frames')]
assert (GAME/EXE).exists(), 'test executable missing'
assert not any(p.exists() for p in flags+extra), 'conflicting active benchmark markers'
before={p.name for p in PERF.iterdir() if p.is_dir()}
started=time.time()
try:
    for name,val in MARKERS.items():
        (DEBUG/name).write_text(val,encoding='ascii')
    print('LOD3_RETRY START',time.strftime('%H:%M:%S'),flush=True)
    bench(EXE,5000)
    newer=[p for p in PERF.iterdir() if p.is_dir() and p.name not in before]
    assert newer, 'No new performance log was written'
    folder=max(newer,key=lambda p:p.stat().st_mtime)
    lines=(folder/'runtime.log').read_text(encoding='utf-8',errors='replace').splitlines()
    result=[x for x in lines if '[PERF TEST] RESULT frames=5000' in x]
    print('LOD3_RETRY SESSION',folder.name,flush=True)
    for key in ('[LEVEL PC GPU] texture LOD experiment=',
                '[LEVEL PC GPU] retail selector faces exact=',
                '[PERF TEST] RESULT'):
        for row in [x for x in lines if key in x][-2:]:
            print('LOD3_RETRY LOG',row,flush=True)
    assert result, 'Test did not complete 5000 measured frames; screenshots not validated'
    captured=[]
    for frame in (240,800,1500,2500,3800):
        pic=DEBUG/f'level_pc_series_after_{frame:04d}.ppm'
        assert pic.exists() and pic.stat().st_mtime >= started-2, f'Stale or missing screenshot {frame}'
        im=Image.open(pic).convert('RGB')
        im.thumbnail((540,330))
        captured.append((frame,im.copy()))
    canvas=Image.new('RGB',(1620,720))
    draw=ImageDraw.Draw(canvas)
    for i,(frame,im) in enumerate(captured):
        x=(i%3)*540
        y=(i//3)*360
        canvas.paste(im,(x,y+18))
        draw.text((x+7,y+4),f'GPU LOD=3 RETRY FRAME={frame}',fill='white')
    target=DEBUG/'pc_gpu_lod_3_retry_20261009.jpg'
    canvas.save(target,'JPEG',quality=80)
    print('LOD3_RETRY SUCCESS',str(target),'bytes',target.stat().st_size,flush=True)
finally:
    for f in flags:
        f.unlink(missing_ok=True)
    print('LOD3_RETRY MARKERS CLEANED',flush=True)
