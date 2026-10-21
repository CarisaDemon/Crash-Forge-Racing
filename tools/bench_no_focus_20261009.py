"""Unattended CTR native stress benchmark; never synthesizes keyboard or mouse.
Launches a non-focusable SDL3 window, caps measurement frames, clean auto-exit,
and summarizes exact 8-bot Oxide stress frames. Call only with user permission.
"""
from pathlib import Path
import subprocess,sys,time,csv,statistics,os
GAME=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
PERF=GAME/'debug'/'perf'
MARK=GAME/'debug'
MAX_WAIT=260
def log(*a): print(*a,flush=True)
def bench(exename,frames,extra_args=()):
    exe=GAME/exename
    assert exe.exists(),str(exe)
    assert 5000<=frames<=200000
    assert not any((MARK/m).exists() for m in ('perf.autorun','perf.exit_after_stress','perf.stop_after_frames')), 'Other benchmark markers already present'
    files=list(PERF.iterdir())
    before={p.name for p in files if p.is_dir()}
    for m,txt in (('perf.autorun',''),('perf.exit_after_stress',''),('perf.stop_after_frames',str(frames)+'\n')):
        (MARK/m).write_text(txt,encoding='ascii')
    started=time.monotonic()
    startup=None
    if os.name=='nt':
        startup=subprocess.STARTUPINFO()
        startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow=8 # SW_SHOWNA = show without activating
    proc=None
    try:
        log('BENCH',exe.name,'MEASURED_FRAMES',frames,'USER_INPUT_UNTOUCHED=YES')
        # Mute only this game's audio for unattended tests; never change
        # Windows master volume or any other app's volume.
        game_env=os.environ.copy()
        game_env['SDL_AUDIODRIVER']='dummy'
        log('GAME_AUDIO_MUTED=YES','SDL_DRIVER=dummy')
        cmd=[str(exe)]+list(extra_args)
        if extra_args: log('GAME_ARGS',repr(list(extra_args)))
        proc=subprocess.Popen(cmd,cwd=str(GAME),startupinfo=startup,env=game_env)
        log('GAME_PID',proc.pid)
        last=0
        while True:
            rc=proc.poll()
            if rc is not None:log('GAME_EXIT_CODE',rc);break
            elapsed=time.monotonic()-started
            if elapsed>MAX_WAIT:
                log('TIMEOUT',int(elapsed),'TERMINATING_OWN_PID',proc.pid)
                proc.terminate()
                try:proc.wait(timeout=8)
                except subprocess.TimeoutExpired:proc.kill()
                break
            if int(elapsed)//12 >last:
                last=int(elapsed)//12
                log('PROGRESS_ELAPSED_S',round(elapsed,1))
            time.sleep(0.55)
        time.sleep(0.4)
        new=[p for p in PERF.iterdir() if p.is_dir() and p.name not in before]
        if not new:
            log('NO_NEW_PERF_DIR');return
        latest=max(new,key=lambda x:x.stat().st_mtime)
        log('PERF_DIR',latest)
        runtime=latest/'runtime.log'
        if runtime.exists():
            lines=runtime.read_text(encoding='utf8',errors='replace').splitlines()
            for l in lines:
                if ('[PERF TEST]' in l or 'process priority' in l or 'NOT_FOCUSABLE' in l or 'OpenGL version' in l):
                    log('LOG',l)
        csvpath=latest/'frame_times.csv'
        if not csvpath.exists():return
        metrics=['total_ms','mainframe_level_geometry_ms','level_draw_ovr_ms',
                 'mainframe_execute_instances_ms','mainframe_effects_ms',
                 'render_submit_ms','draw_otag_parse_ms','gpu_frame_ms_latest',
                 'draw_calls','triangles']
        vals={key:[] for key in metrics}
        with csvpath.open(encoding='utf8',newline='',errors='replace',buffering=2**20) as f:
            for row in csv.DictReader(f):
                if not (row['level_id']=='13' and row['bool_demo_mode']=='1'
                        and row['game_mode1']=='4194304' and row['loading_stage']=='-1'):
                    continue
                for k in metrics:
                    vals[k].append(float(row[k]))
        n=len(vals['total_ms'])
        if n:
            t=sorted(vals['total_ms'])
            log('OXIDE8_FRAMES',n,'FPS',round(1000/statistics.fmean(t),2),
                'AVG_FRAME_MS',round(statistics.fmean(t),4),
                'P95_MS',round(t[int(.95*(n-1))],3),
                'P99_MS',round(t[int(.99*(n-1))],3))
            log('BREAKDOWN',' '.join(f'{k}={statistics.fmean(v):.4f}' for k,v in vals.items() if k!='total_ms'))
        else: log('NO_MATCHED_STRESS_FRAMES')
    finally:
        for m in ('perf.autorun','perf.exit_after_stress','perf.stop_after_frames'):
            try:(MARK/m).unlink(missing_ok=True)
            except OSError as e:log('MARKER_CLEANUP_ERROR',m,e)
        log('BENCH_COMPLETE')
if __name__=='__main__':
    bench(sys.argv[1],int(sys.argv[2]))
