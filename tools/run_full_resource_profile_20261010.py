"""Unattended comprehensive Crash Forge stress diagnostic (Win32/PDH + engine).
Outputs full_resources.csv, full_profile_report.txt and stdout_timestamped.log
alongside original engine frame_times.csv. No keyboard or mouse input.
"""
from pathlib import Path
import os,time,json,csv,subprocess,threading,collections,statistics,datetime,hashlib,sys,re
from system_sampler_20261010 import SystemSampler
from bench_no_focus_20261009 import GAME,PERF,MARK
ROOT=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
MARKERS=('perf.autorun','perf.exit_after_stress','perf.stop_after_frames')
FPS_STRESS={'level_id':'13','game_mode1':'4194304','bool_demo_mode':'1','loading_stage':'-1'}
FIELDS=['total_ms','work_ms','gpu_frame_ms_latest','draw_calls','triangles','gpu_splits','texture_binds',
 'shader_switches','vram_upload_bytes','audio_underrun_delta','audio_overflow_delta','vram_upload_calls',
 'game_logic_ms','render_frame_ms','mainframe_setup_ms','mainframe_effects_ms','mainframe_hud_ms',
 'mainframe_queue_instances_ms','mainframe_execute_instances_ms','mainframe_level_geometry_ms',
 'level_renderlists_ms','level_draw_ovr_ms','level_sky_ms','water_render_ms','particle_render_ms',
 'mainframe_post_level_ms','mainframe_ui_ms','mainframe_render_vsync_ms','platform_end_frame_ms',
 'platform_end_scene_ms','render_submit_ms','platform_begin_scene_ms','draw_otag_ms',
 'draw_otag_parse_ms','draw_all_splits_ms','renderer_begin_scene_ms','renderer_update_vram_ms',
 'renderer_vertex_upload_ms','renderer_draw_triangles_ms','framebuffer_store_ms','framebuffer_resize_ms',
 'framebuffer_blit_ms','framebuffer_flush_ms','framebuffer_alloc_ms','framebuffer_readback_ms',
 'framebuffer_pack_ms','framebuffer_vram_upload_ms','swap_window_ms','vsync_wait_ms',
 'high_refresh_wait_ms','audio_vblank_ms']
def avg(xs):return statistics.fmean(xs) if xs else 0
def percentile(xs,p):
 s=sorted(xs);return s[max(0,min(len(s)-1,int((len(s)-1)*p)))] if s else 0
def meanrows(rows,k):return avg([float(r.get(k) or 0) for r in rows])
def inspect_frames(path):
 data=[];columns=[]
 with open(path,encoding='utf-8',errors='replace',newline='',buffering=2**20) as f:
  rd=csv.DictReader(f);columns=rd.fieldnames
  for line in rd:
   if all(line.get(k)==v for k,v in FPS_STRESS.items()):
    data.append(line)
 if not data:
  return {},'NO_MATCHED_STRESS_FRAMES'
 results={}
 present=[k for k in FIELDS if k in columns]
 for k in present:
  vals=[float(r[k] or 0) for r in data]
  results[k]={'average':round(avg(vals),4),'p95':round(percentile(vals,.95),4),'p99':round(percentile(vals,.99),4),'max':round(max(vals),4)}
 total=[float(r['total_ms']) for r in data]
 roots=sorted((k for k in present if k.endswith('_ms') and k not in ('total_ms','work_ms')),
    key=lambda k:results[k]['average'],reverse=True)
 worst=sorted(data,key=lambda x:float(x['total_ms']),reverse=True)[:14]
 lines=[
 f'FRAMES_MEASURED {len(data)}',
 f'AVERAGE_FPS {1000/avg(total):.2f} FRAME_AVG_MS {avg(total):.3f} P95_MS {percentile(total,.95):.3f} P99_MS {percentile(total,.99):.3f} MAX_MS {max(total):.3f}',
 f'AVERAGE_GPU_MS {results.get("gpu_frame_ms_latest",{}).get("average",0):.3f} (asynchronous engine GPU timer, not equal to GPU utilization percent)',
 f'AVERAGE_DRAW_CALLS {results.get("draw_calls",{}).get("average",0):.1f} TRIANGLES {results.get("triangles",{}).get("average",0):.1f}',
 'STAGE AVERAGES -- nested stages CAN OVERLAP parent stages, do not sum:',
 ]+[f' {k:43s} avg={results[k]["average"]:.4f}ms p99={results[k]["p99"]:.4f}ms max={results[k]["max"]:.4f}ms' for k in roots]
 lines+=['WORST FRAMES (per-frame root cause attribution):']
 for row in worst:
  lines.append(' frame={frame_index} time={total_ms}ms dom={dominant_bucket}:{dominant_ms}ms GPU={gpu_frame_ms_latest}ms geometry={mainframe_level_geometry_ms}ms instances={mainframe_execute_instances_ms}ms effects={mainframe_effects_ms}ms submit={render_submit_ms}ms swap={swap_window_ms}ms'.format(**row))
 return results,'\n'.join(lines)
def assess_samples(samples):
 measured=[r for r in samples if r.get('phase')=='measuring']
 if not measured:measured=[]
 lines=[f'OS_RESOURCE_SAMPLES_TOTAL {len(samples)} MEASURING {len(measured)}']
 keys=[
 'proc_cpu_core_pct','proc_cpu_machine_pct','sys_cpu_total_pct','sys_core_peak_pct',
 'top_thread_cpu_pct','threads','cpu_clock_avg_mhz','gpu_3d_proc_pct','gpu_copy_proc_pct',
 'gpu_all_proc_engine_sum_pct','gpu_3d_system_pct','gpu_temp_c',
 'gpu_core_clock_mhz','gpu_memory_clock_mhz','gpu_activity_adl_pct','gpu_voltage_mv','gpu_vram_dedicated_mb',
 'gpu_shared_mb','gpu_committed_mb','gpu_total_adapter_dedicated_mb',
 'gpu_local_usage_mb','working_set_mb','working_set_peak_mb','private_commit_mb',
 'page_faults_per_s','sys_ram_used_pct','sys_ram_available_mb','handles',
 'process_disk_read_mbps','process_disk_write_mbps','sys_disk_busy_total_pct','sys_disk_queue'
 ]
 data={}
 for k in keys:
  vals=[float(r[k]) for r in measured if r.get(k) is not None]
  if vals:
   data[k]={'average':round(avg(vals),3),'p95':round(percentile(vals,.95),3),'max':round(max(vals),3)}
   lines.append(f' {k:37s} avg={avg(vals):9.3f} p95={percentile(vals,.95):9.3f} max={max(vals):9.3f}')
 cpuThreads=collections.defaultdict(list)
 for r in measured:
  for i in range(1,4):
   tid=r.get(f'thread{i}_id');pct=r.get(f'thread{i}_cpu_pct',0)
   if tid:cpuThreads[tid].append(float(pct))
 lines.append('HOTTEST_OS_THREADS (% CPU of one physical core):')
 for tid,loads in sorted(cpuThreads.items(),key=lambda x:max(x[1]),reverse=True)[:10]:
  lines.append(f' thread={tid} peak={max(loads):.2f}% avg_in_top3={avg(loads):.2f}% samples_in_top3={len(loads)}')
 return data,'\n'.join(lines)
def run(exename,mask=0,frames=5000,interval=0.55):
 assert 5000<=frames<=200000
 assert mask in (0,1,2,3,4,5,6,7)
 exe=GAME/exename
 assert exe.is_file(),f'Missing QA/game executable {exe}'
 assert not any((MARK/k).exists() for k in MARKERS),'Another benchmark active'
 marker=MARK/'stress_ablation_mask.txt'
 phase_enable=MARK/'stress_resource_timing_qa.enable'
 phase_status=MARK/'stress_resource_timing_qa.active'
 assert not marker.exists(),'Existing ablation file - refuse to overwrite'
 assert not phase_enable.exists() and not phase_status.exists(),'Existing profiler phase markers'
 before={p.name for p in PERF.iterdir() if p.is_dir()}
 existing=(GAME/'ctr-native.exe')
 exe_hash=hashlib.sha256(exe.read_bytes()).hexdigest()
 main_hash=hashlib.sha256(existing.read_bytes()).hexdigest()
 output=ROOT/f'comprehensive_profiler_{time.strftime("%Y%m%d_%H%M%S")}.log'
 stdoutlines=[]
 events={'start':None,'end':None}
 logfile=output.open('w',encoding='utf-8',buffering=1)
 proc=None;sampler=None;samples=[];lastprogress=0
 try:
  for key in MARKERS:(MARK/key).write_text(str(frames) if key=='perf.stop_after_frames' else '',encoding='ascii')
  if mask:marker.write_text(str(mask)+'\n',encoding='ascii')
  phase_enable.write_text('1\n',encoding='ascii')
  env=os.environ.copy();env['SDL_AUDIODRIVER']='dummy'
  startup=None
  if os.name=='nt':
   startup=subprocess.STARTUPINFO()
   startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
   startup.wShowWindow=8
  t0=time.monotonic()
  print('COMPREHENSIVE_RUN',exename,'ABLATION_MASK',mask,'FRAMES',frames,'INPUT_UNTOUCHED=YES AUDIO_DRIVER=dummy',flush=True)
  proc=subprocess.Popen([str(exe)],cwd=str(GAME),env=env,startupinfo=startup,
                        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                        text=True,encoding='utf-8',errors='replace',bufsize=1)
  def reader():
   for line in proc.stdout:
    l=line.rstrip('\r\n');at=time.monotonic()
    logfile.write(f'{at-t0:.3f} {l}\n')
    if '[PERF TEST] measurement started' in l and events['start'] is None:events['start']=at
    if '[PERF TEST] RESULT frames=' in l and events['end'] is None:events['end']=at
    if '[MODEL GPU QA]' in l:pass
   proc.stdout.close()
  th=threading.Thread(target=reader,daemon=True);th.start()
  sampler=SystemSampler(proc.pid)
  next_sample=time.monotonic()
  while proc.poll() is None:
   now=time.monotonic()
   if now-t0>260:
    print('TIMEOUT - terminating own benchmark PID',proc.pid,flush=True)
    proc.terminate();break
   if phase_status.exists():
    try:
     status=phase_status.read_text(errors='replace')
     if 'begin' in status and events['start'] is None:events['start']=now
     if 'end' in status and events['start'] is not None and events['end'] is None:events['end']=now
    except OSError:pass
   if now>=next_sample:
    phase='measuring' if events['start'] and not events['end'] else 'bootstrap' if not events['start'] else 'finished'
    samples.append(sampler.collect(phase=phase))
    next_sample=now+interval
   if now-t0-lastprogress>15:
    lastprogress=now-t0
    print('SAMPLE_PROGRESS',round(now-t0,1),'s',len(samples),'samples phase',phase,flush=True)
   time.sleep(.06)
  try:proc.wait(timeout=7)
  except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=5)
  th.join(timeout=3)
  print('BENCH_EXIT',proc.returncode,'OS_SAMPLES',len(samples),'ENGINE_MEASURE_STARTED',bool(events['start']),flush=True)
 finally:
  if sampler:sampler.close()
  logfile.close()
  for key in MARKERS:
   try:(MARK/key).unlink(missing_ok=True)
   except Exception as e:print('CLEAN_ERR',key,e,flush=True)
  if mask:marker.unlink(missing_ok=True)
  phase_enable.unlink(missing_ok=True)
  phase_status.unlink(missing_ok=True)
 sess=[p for p in PERF.iterdir() if p.is_dir() and p.name not in before]
 if not sess:
  print('ERROR: no engine performance session; console log:',output,flush=True)
  return
 session=max(sess,key=lambda p:p.stat().st_mtime)
 if not session.joinpath('frame_times.csv').is_file():
  print('ERROR: engine session missing frame CSV; console log:',output,flush=True)
  return
 headers=[]
 for r in samples:
  for key in r:
   if key not in headers:headers.append(key)
 outf=session/'full_os_resources.csv'
 with outf.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=headers,extrasaction='ignore');w.writeheader();w.writerows(samples)
 stages,engine_text=inspect_frames(session/'frame_times.csv')
 os_result,os_text=assess_samples(samples)
 meta={
 'executable':str(exe),'exe_sha256':exe_hash,'main_exe_sha256':main_hash,
 'ablated_parts_mask':mask,'frames_requested':frames,'os_sample_count':len(samples),
 'measurement_duration_s':round(events['end']-events['start'],3) if events['start'] and events['end'] else None,
 'measure_started_s':round(events['start']-t0,3) if events['start'] else None,
 'sound':'SDL_AUDIODRIVER=dummy','controls':'NOT_FOCUSABLE no user input','session':str(session),
 'external_perf_api_errors':sampler.errors if sampler else {},
 'unavailable_sensors':'CPU package temperature and GPU electrical power (watts) unavailable from Windows standard counters; GPU clock/temp/voltage read-only via AMD ADL if supported',
 'engine_stages':stages,'os_metric_statistics':os_result}
 (session/'full_profile_data.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding='utf-8')
 report=(
 'CRASH FORGE FULL RESOURCE PROFILE\n'
 f'RUN {time.strftime("%Y-%m-%d %H:%M:%S")} exe={exename} mask={mask} 32bit native\n'
 f'SHA256 {exe_hash}\nMAIN_SHA256 {main_hash}\n'
 f'SILENT SDL_AUDIODRIVER=dummy, no keyboard/mouse, NOT_FOCUSABLE.\n'
 f'MEASUREMENT_WINDOW {meta["measure_started_s"]}s after launch; duration {meta["measurement_duration_s"]}s\n'
 'CAVEAT: GPU timer measurements are asynchronous and can lag; OS utilization sampled separately.\n'
 'CAVEAT: rendering ablation deliberately changes scene workload/visibility; interpret ONLY as upper-bound diagnostics.\n'
 'CAVEAT: CSV engine buckets may be nested; do not add overlapping times together.\n'
 'CAVEAT: AMD ADL provides GPU clocks/temp when supported; CPU package temp and GPU watts unavailable.\n\n'
 +engine_text+'\n\n'+os_text+'\n')
 (session/'full_profile_report.txt').write_text(report,encoding='utf-8')
 (session/'stdout_timestamped.log').write_text(output.read_text(errors='replace'),encoding='utf-8')
 print('PERF_SESSION',session,flush=True)
 print('WINDOW',meta['measure_started_s'],meta['measurement_duration_s'],flush=True)
 print('REPORT',session/'full_profile_report.txt',flush=True)
 print(engine_text.split('STAGE AVERAGES')[0],flush=True)
 for key in ('proc_cpu_core_pct','top_thread_cpu_pct','sys_core_peak_pct','gpu_3d_proc_pct','gpu_vram_dedicated_mb','working_set_mb','cpu_clock_avg_mhz','gpu_temp_c','gpu_core_clock_mhz'):
  print('RESOURCE',key,os_result.get(key),flush=True)
 print('CLEANUP=YES MAIN_UNMODIFIED=',hashlib.sha256(existing.read_bytes()).hexdigest()==main_hash,flush=True)
 if '[PERF TEST] RESULT frames=' not in output.read_text(errors='replace'):
  print('WARNING: no successful completed test in console output',flush=True)
if __name__=='__main__':
 run(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 0,int(sys.argv[3]) if len(sys.argv)>3 else 5000)
