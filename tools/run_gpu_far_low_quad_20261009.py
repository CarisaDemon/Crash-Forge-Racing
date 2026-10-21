"""QA native PC far low-LOD quad against retail render; no input capture."""
from pathlib import Path
from bench_no_focus_20261009 import bench
from PIL import Image, ImageDraw
import time
game = Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
debug = game / 'debug'
exe = 'ctr_native_gpu_far_low_quad_20261009.exe'
flags = {
    'level_pc_gpu_far_low_quad_qa.enable': '1',
    'level_pc_gpu_replace_stress.txt': '1',
    'level_pc_material_preview.enable': '1',
    'level_pc_gpu_depth_stress.enable': '1',
    'level_pc_gpu_draw_early_stress.enable': '1',
    'level_pc_snapshot.enable': '1',
    'level_pc_snapshot_series.enable': '1',
}
paths = [debug / name for name in flags]
assert (game / exe).exists(), 'No validated QA EXE'
assert not any(p.exists() for p in paths), 'Concurrent test markers detected'
assert not (debug / 'level_pc_depth_interop_stress.enable').exists()
previous = {p.name for p in (debug / 'perf').iterdir() if p.is_dir()}
started = time.time()
try:
    for name, value in flags.items():
        (debug / name).write_text(value, encoding='ascii')
    print('FAR_LOW_QUAD_QA_BEGIN', flush=True)
    bench(exe, 5000)
    sessions = [p for p in (debug / 'perf').iterdir() if p.is_dir() and p.name not in previous]
    assert sessions, 'No new benchmark session'
    session = max(sessions, key=lambda p: p.stat().st_mtime)
    lines = (session / 'runtime.log').read_text(encoding='utf-8', errors='replace').splitlines()
    perf = [x for x in lines if '[PERF TEST] RESULT frames=5000' in x]
    assert perf, 'Benchmark did not complete 5000 frames'
    print('FAR_LOW_QUAD_PERF', session.name, perf[-1], flush=True)
    for pattern in ('QA using one full low-detail quad', 'static VBO uploaded'):
        for line in [s for s in lines if pattern in s][-1:]:
            print('FAR_LOW_QUAD_LOG', line, flush=True)
    canvas = Image.new('RGB', (1620, 720))
    draw = ImageDraw.Draw(canvas)
    for i, frame in enumerate((240, 800, 1500, 2500, 3800)):
        imagepath = debug / f'level_pc_series_after_{frame:04d}.ppm'
        assert imagepath.exists() and imagepath.stat().st_mtime >= started - 2, 'Stale snapshot'
        pic = Image.open(imagepath).convert('RGB')
        pic.thumbnail((540, 330))
        x = i % 3 * 540
        y = i // 3 * 360
        canvas.paste(pic, (x, y + 18))
        draw.text((x + 7, y + 3), f'LOW QUAD GPU FRAME {frame}', fill='white')
    imageout = debug / 'pc_gpu_far_low_quad_20261009.jpg'
    canvas.save(imageout, quality=83)
    print('FAR_LOW_QUAD_IMAGE', imageout, flush=True)
finally:
    for p in paths:
        p.unlink(missing_ok=True)
    print('FAR_LOW_QUAD_FLAGS_CLEANED', flush=True)
