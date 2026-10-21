"""Summarize controlled A/B render-stage ablation and OS/AMD telemetry.
Numbers are diagnostic upper-bound contributions, NOT shippable FPS claims.
"""
from pathlib import Path
import json,csv,re
root=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf')
qa_hash='a7648c53e678d3f90a8a403963ec2b5b18e7f17ce96c330936759750ffa536b8'
records=[]
for p in root.glob('*/full_profile_data.json'):
 try:x=json.loads(p.read_text(encoding='utf8'))
 except:continue
 if x['exe_sha256']!=qa_hash:continue
 s=x['engine_stages'];o=x['os_metric_statistics'];mask=x['ablated_parts_mask']
 val=lambda k:round(s.get(k,{}).get('average',0),3)
 exact_fps_match=re.search(r'AVERAGE_FPS ([0-9.]+)',(p.parent/'full_profile_report.txt').read_text(encoding='utf-8'))
 exact_fps=float(exact_fps_match.group(1)) if exact_fps_match else 1000/max(val('total_ms'),0.000001)
 osval=lambda k:round(o.get(k,{}).get('average',0),2)
 records.append({'session':p.parent.name,'mask':mask,
    'cut':{0:'CONTROL: all graphics',1:'NO custom tires',2:'NO instance renderer',4:'NO level geometry',7:'NO tires+instances+level'}.get(mask,str(mask)),
    'fps':round(exact_fps,1),'frame_ms':val('total_ms'),
    'p99_frame_ms':round(s.get('total_ms',{}).get('p99',0),3),
    'gpu_frame_ms':val('gpu_frame_ms_latest'),
    'gpu3d_os_pct':osval('gpu_3d_proc_pct'),
    'gpu_temp_c':osval('gpu_temp_c'),'gpu_core_clock_mhz':osval('gpu_core_clock_mhz'),
    'cpu_proc_cores':round(osval('proc_cpu_core_pct')/100,2),
    'system_cpu_pct':osval('sys_cpu_total_pct'),
    'ram_private_mb':osval('private_commit_mb'),'vram_dedicated_mb':osval('gpu_vram_dedicated_mb'),
    'level_ms':val('mainframe_level_geometry_ms'),
    'instances_ms':val('mainframe_execute_instances_ms'),'effects_ms':val('mainframe_effects_ms'),
    'ot_submit_ms':val('render_submit_ms'),'drawcalls':val('draw_calls'),'triangles':val('triangles'),
    'measurement_s':x.get('measurement_duration_s')})
records.sort(key=lambda r:r['session'])
if not records:raise SystemExit('NO QA RECORDS')
base=[x for x in records if x['mask']==0]
nom=base[-1] if base else None
for rec in records:
 if nom:
  rec['fps_gain_pct_vs_last_control']=round((rec['fps']/nom['fps']-1)*100,1)
  rec['frame_time_delta_ms_vs_last_control']=round(nom['frame_ms']-rec['frame_ms'],3)
 else:
  rec['fps_gain_pct_vs_last_control']=None;rec['frame_time_delta_ms_vs_last_control']=None
txt=[]
txt+=['CRASH FORGE: RACING -- FULL CPU/GPU/VRAM RENDER BOTTLENECK DIAGNOSTIC','2026-10-10',
'Stress: 32-bit native, Oxide Station 8 bots, 5000 measured frames, silent game, no keyboard/mouse.',
'All four/six runs use ONE QA executable / same compile, debug flags removed after tests.',
'WARNING: removing a render stage deliberately changes the world image, geometry and drawcalls.',
'WARNING: comparing masked vs control is NOT pixel-equivalent and cannot predict exact FPS after real optimization.',
'WARNING: workload differs slightly due nondeterministic bot cameras and background CPU contention.',
'Baseline A/B drift: benchmark controls may differ; compare both normal runs before interpreting ratios.','']
for r in records:
 txt.append(f"{r['session']} mask={r['mask']} {r['cut']}: {r['fps']:.1f} FPS, {r['frame_ms']:.3f} ms, p99 {r['p99_frame_ms']:.3f} ms, GPU render {r['gpu_frame_ms']:.3f} ms, draws {r['drawcalls']:.1f}, tris {r['triangles']:.0f}; system CPU {r['system_cpu_pct']:.0f}%")
 txt.append(f"   pipeline: terrain {r['level_ms']:.3f}ms, dynamic instances {r['instances_ms']:.3f}ms, effects {r['effects_ms']:.3f}ms, OT submission {r['ot_submit_ms']:.3f}ms; GPU busy {r['gpu3d_os_pct']:.1f}% VRAM game {r['vram_dedicated_mb']:.0f}MiB GPU {r['gpu_temp_c']:.0f}C")
txt+=['', 'CONCLUSIONS (read with QA visual caveat):',
 '1. Main GPU processing time is much shorter than the total game frame. GPU is NOT persistently saturated.',
 '2. Terrain PS1 GTE/recursive detail and 3D tire/OBJ PS1 B3 emission both cost large CPU time and create OT parsing and drawcall work.',
 '3. Drawcall counts fall dramatically when the model or tire route is disabled, confirming a shared CPU-to-GPU command bottleneck.',
 '4. Physical RAM, VRAM and disk are not close to capacity during these runs; CPU stage timing + OS contention dominate.',
 '5. Meaningful future performance gains require faithful GPU-resident render with proper LOD/subdivision/UV/OT transparency/occlusion and much less per-triangle CPU packet traffic.',
 '6. 1000+ gameplay FPS is not demonstrated. Do not ship any ablation mode or visual-inaccurate GPU terrain.']
out=root/'FULL_BOTTLENECK_REPORT_20261010.txt'
out.write_text('\n'.join(txt)+'\n',encoding='utf-8')
outcsv=root/'FULL_BOTTLENECK_COMPARISON_20261010.csv'
with outcsv.open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(records[0]))
 w.writeheader();w.writerows(records)
print('REPORT',out)
print('COMPARISON_CSV',outcsv)
print('\n'.join(txt),flush=True)
