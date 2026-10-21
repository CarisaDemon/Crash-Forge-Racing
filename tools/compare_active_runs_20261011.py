"""Compare the exact same track under fast vs slow active gameplay; no game mutation."""
from pathlib import Path
import csv,sys,collections,statistics
src=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf\2026-10-10_23-56-20_v2.0.8\frame_times.csv")
intervals=[
 ('normal_cove_A',70603,111110),('custom_cove_A',120579,129961),
 ('custom_cove_B',151050,161786),('normal_cove_B',60457,65850),
 ('other_track7',182296,184472)]
cols=('work_ms','game_logic_ms','mainframe_level_geometry_ms','level_draw_ovr_ms','level_sky_ms',
      'mainframe_effects_ms','mainframe_execute_instances_ms','draw_otag_parse_ms','render_submit_ms',
      'renderer_vertex_upload_ms','renderer_draw_triangles_ms','renderer_update_vram_ms','swap_window_ms',
      'gpu_frame_ms_latest','draw_calls','triangles','gpu_splits','texture_binds','shader_switches','elapsed_time_ms')
buf={name:{col:[] for col in cols} for name,_,_ in intervals}
with src.open(encoding='utf-8-sig',newline='') as file:
    reader=csv.reader(file)
    head=next(reader); ix={k:head.index(k) for k in cols}
    lvl=head.index('level_id');mode=head.index('game_mode1')
    for line,n in enumerate(reader):
        for name,lo,hi in intervals:
            if line <lo or line>hi: continue
            if int(n[lvl]) != (7 if name=='other_track7' else 3) or int(n[mode])&15:
                continue
            for col in cols: buf[name][col].append(float(n[ix[col]]))
            break
def p(a,q):
    b=sorted(a);r=(len(b)-1)*q;i=int(r)
    return b[i]*(1-(r-i))+b[min(i+1,len(b)-1)]*(r-i)
for name in buf:
    n=len(buf[name]['work_ms'])
    print('\n===',name,'valid frames',n,'===')
    if n==0: continue
    for col in cols:
        a=buf[name][col]; print('%-33s mean=%7.3f p50=%7.3f p95=%7.3f p99=%7.3f'%(col,sum(a)/n,p(a,.5),p(a,.95),p(a,.99)))
    geom=buf[name]['mainframe_level_geometry_ms']
    sky=buf[name]['level_sky_ms'];terrain=buf[name]['level_draw_ovr_ms']
    print('GEOMETRY_LEVEL_AVG',round(sum(geom)/n,3),'SKY_AVG',round(sum(sky)/n,3),'LEVEL_DRAW_AVG',round(sum(terrain)/n,3))
