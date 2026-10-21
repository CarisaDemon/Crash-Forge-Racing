"""Windows external telemetry for Crash Forge: Racing stress runs.
Read-only Windows/PDH counters. Nothing modifies gameplay or desktop input.
CPU incl. hottest threads; GPU engines+VRAM; process RAM/IO; core clocks; disk.
"""
import ctypes,os,re,time,win32api,win32con,win32pdh,win32process
from ctypes import wintypes
from amd_adl_readonly_20261010 import ADLSensors
MB=1048576.0
class MEMORYSTATUSEX(ctypes.Structure):
 _fields_=[('dwLength',wintypes.DWORD),('dwMemoryLoad',wintypes.DWORD),
  ('ullTotalPhys',ctypes.c_ulonglong),('ullAvailPhys',ctypes.c_ulonglong),
  ('ullTotalPageFile',ctypes.c_ulonglong),('ullAvailPageFile',ctypes.c_ulonglong),
  ('ullTotalVirtual',ctypes.c_ulonglong),('ullAvailVirtual',ctypes.c_ulonglong),
  ('ullAvailExtendedVirtual',ctypes.c_ulonglong)]
class THREADENTRY32(ctypes.Structure):
 _fields_=[('dwSize',wintypes.DWORD),('cntUsage',wintypes.DWORD),
 ('th32ThreadID',wintypes.DWORD),('th32OwnerProcessID',wintypes.DWORD),
 ('tpBasePri',wintypes.LONG),('tpDeltaPri',wintypes.LONG),('dwFlags',wintypes.DWORD)]
kernel=ctypes.WinDLL('kernel32',use_last_error=True)
kernel.CreateToolhelp32Snapshot.argtypes=[wintypes.DWORD,wintypes.DWORD]
kernel.CreateToolhelp32Snapshot.restype=wintypes.HANDLE
kernel.Thread32First.argtypes=[wintypes.HANDLE,ctypes.POINTER(THREADENTRY32)]
kernel.Thread32Next.argtypes=[wintypes.HANDLE,ctypes.POINTER(THREADENTRY32)]
kernel.CloseHandle.argtypes=[wintypes.HANDLE]
kernel.GetProcessHandleCount.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]
kernel.GlobalMemoryStatusEx.argtypes=[ctypes.POINTER(MEMORYSTATUSEX)]
# Query only threads that belong to the benchmark PID.
def get_threads(pid):
 snap=kernel.CreateToolhelp32Snapshot(0x00000004,0)
 if snap in (None,ctypes.c_void_p(-1).value):return []
 entry=THREADENTRY32();entry.dwSize=ctypes.sizeof(entry);ids=[]
 try:
  ok=kernel.Thread32First(snap,ctypes.byref(entry))
  while ok:
   if entry.th32OwnerProcessID==pid:ids.append(int(entry.th32ThreadID))
   ok=kernel.Thread32Next(snap,ctypes.byref(entry))
 finally:kernel.CloseHandle(snap)
 return ids
def cpu_ticks(d):
 return (int(d['KernelTime'])+int(d['UserTime']))/1e7
def clamp(v,lo=0.0,hi=100.0):
 return min(hi,max(lo,v))
class SystemSampler:
 def __init__(self,pid):
  self.pid=pid;self.start=time.monotonic();self.last_time=None
  self.adl=ADLSensors()
  self.last_cpu=None;self.last_io=None;self.last_fault=None;self.prev_threads={}
  self.query=win32pdh.OpenQuery();self.counters={};self.errors={}
  cp={
  'gpu_engines':(r'\GPU Engine(*)\Utilization Percentage',win32pdh.PDH_FMT_DOUBLE),
  'gpu_process_vram':(r'\GPU Process Memory(*)\Dedicated Usage',win32pdh.PDH_FMT_LARGE),
  'gpu_process_shared':(r'\GPU Process Memory(*)\Shared Usage',win32pdh.PDH_FMT_LARGE),
  'gpu_process_committed':(r'\GPU Process Memory(*)\Total Committed',win32pdh.PDH_FMT_LARGE),
  'gpu_adapter_vram':(r'\GPU Adapter Memory(*)\Dedicated Usage',win32pdh.PDH_FMT_LARGE),
  'gpu_adapter_committed':(r'\GPU Adapter Memory(*)\Total Committed',win32pdh.PDH_FMT_LARGE),
  'gpu_local_vram':(r'\GPU Local Adapter Memory(*)\Local Usage',win32pdh.PDH_FMT_LARGE),
  'cpu_core':('\\Procesador(*)\\% de tiempo de procesador',win32pdh.PDH_FMT_DOUBLE),
  'cpu_mhz':('\\Informaci\u00f3n del procesador(*)\\Frecuencia actual',win32pdh.PDH_FMT_DOUBLE),
  'disk_busy':('\\Disco f\u00edsico(*)\\% de tiempo de disco',win32pdh.PDH_FMT_DOUBLE),
  'disk_queue':('\\Disco f\u00edsico(*)\\Longitud actual de la cola de disco',win32pdh.PDH_FMT_DOUBLE),
  }
  for name,(path,kind) in cp.items():
   try:self.counters[name]=(win32pdh.AddCounter(self.query,path),kind)
   except Exception as e:self.errors[name]=str(e)
  win32pdh.CollectQueryData(self.query)
  self.proc=win32api.OpenProcess(win32con.PROCESS_QUERY_INFORMATION|win32con.PROCESS_VM_READ,False,pid)
 def close(self):
  self.adl.close()
  try:self.proc.Close()
  except:pass
  try:win32pdh.CloseQuery(self.query)
  except:pass
 def collect(self,seconds=None,phase='bootstrap'):
  t=time.monotonic();delta=max(.001,t-(self.last_time or (t-.5)))
  row={'relative_s':round(t-self.start,3),'t_monotonic':round(t,4),'phase':phase,'pid':self.pid}
  try:
   times=win32process.GetProcessTimes(self.proc);cpu=cpu_ticks(times)
   row['proc_cpu_core_pct']=round((cpu-self.last_cpu)/delta*100,2) if self.last_cpu is not None else 0
   row['proc_cpu_machine_pct']=round(row['proc_cpu_core_pct']/max(1,os.cpu_count() or 1),2)
   row['proc_cpu_kernel_total_s']=round(int(times['KernelTime'])/1e7,3)
   row['proc_cpu_user_total_s']=round(int(times['UserTime'])/1e7,3)
   self.last_cpu=cpu
   mem=win32process.GetProcessMemoryInfo(self.proc)
   row['working_set_mb']=round(mem['WorkingSetSize']/MB,2)
   row['working_set_peak_mb']=round(mem['PeakWorkingSetSize']/MB,2)
   row['private_commit_mb']=round(mem['PagefileUsage']/MB,2)
   row['page_faults_per_s']=round((mem['PageFaultCount']-self.last_fault)/delta,1) if self.last_fault is not None else 0
   self.last_fault=mem['PageFaultCount']
   io=win32process.GetProcessIoCounters(self.proc)
   row['process_disk_read_mbps']=round((io['ReadTransferCount']-(self.last_io or io)['ReadTransferCount'])/delta/MB,3)
   row['process_disk_write_mbps']=round((io['WriteTransferCount']-(self.last_io or io)['WriteTransferCount'])/delta/MB,3)
   row['process_io_other_mbps']=round((io['OtherTransferCount']-(self.last_io or io)['OtherTransferCount'])/delta/MB,3)
   self.last_io=io
   nh=wintypes.DWORD();kernel.GetProcessHandleCount(int(self.proc),ctypes.byref(nh))
   row['handles']=nh.value
  except Exception as e:row['process_error']=str(e)
  ms=MEMORYSTATUSEX();ms.dwLength=ctypes.sizeof(ms)
  if kernel.GlobalMemoryStatusEx(ctypes.byref(ms)):
   row['sys_ram_used_pct']=ms.dwMemoryLoad
   row['sys_ram_available_mb']=round(ms.ullAvailPhys/MB,1)
   row['sys_commit_available_mb']=round(ms.ullAvailPageFile/MB,1)
  try:
   thread_cur={}
   for tid in get_threads(self.pid):
    try:
     th=win32api.OpenThread(0x0800,False,tid)
     x=cpu_ticks(win32process.GetThreadTimes(th));th.Close()
     thread_cur[tid]=x
    except Exception:continue
   loads=sorted(((round((sec-self.prev_threads[tid])/delta*100,2),tid) for tid,sec in thread_cur.items() if tid in self.prev_threads),reverse=True)
   row['threads']=len(thread_cur)
   row['top_thread_cpu_pct']=loads[0][0] if loads else 0
   row['top_thread_id']=loads[0][1] if loads else 0
   for i in range(3):
    row[f'thread{i+1}_id']=loads[i][1] if i<len(loads) else 0
    row[f'thread{i+1}_cpu_pct']=loads[i][0] if i<len(loads) else 0
   self.prev_threads=thread_cur
  except Exception as e:row['thread_error']=str(e)
  try:win32pdh.CollectQueryData(self.query)
  except Exception as e:self.errors['collect']=str(e)
  results={}
  for name,(counter,kind) in self.counters.items():
   try:results[name]=win32pdh.GetFormattedCounterArray(counter,kind)
   except Exception as e:self.errors[name]=str(e);results[name]={}
  for name,field in [('gpu_process_vram','gpu_vram_dedicated_mb'),('gpu_process_shared','gpu_shared_mb'),
   ('gpu_process_committed','gpu_committed_mb')]:
   values=[v for k,v in results.get(name,{}).items() if k.startswith(f'pid_{self.pid}_')]
   row[field]=round(sum(values)/MB,2) if values else 0
  for name,field in [('gpu_adapter_vram','gpu_total_adapter_dedicated_mb'),
   ('gpu_local_vram','gpu_local_usage_mb'),('gpu_adapter_committed','gpu_total_adapter_committed_mb')]:
   vals=list(results.get(name,{}).values())
   row[field]=round(max(vals)/MB,2) if vals else 0
  eng=results.get('gpu_engines',{})
  pideng={k:v for k,v in eng.items() if k.startswith(f'pid_{self.pid}_')}
  t3d=[v for k,v in pideng.items() if k.endswith('engtype_3D')]
  cp=[v for k,v in pideng.items() if 'engtype_Copy' in k]
  row['gpu_3d_proc_pct']=round(max(t3d,default=0),2)
  row['gpu_copy_proc_pct']=round(max(cp,default=0),2)
  row['gpu_all_proc_engine_sum_pct']=round(sum(pideng.values()),2)
  row['gpu_3d_system_pct']=round(max((v for k,v in eng.items() if k.endswith('engtype_3D')),default=0),2)
  core=results.get('cpu_core',{})
  per=[(k,v) for k,v in core.items() if k!='_Total']
  row['sys_cpu_total_pct']=round(core.get('_Total',0),2)
  row['sys_core_peak_pct']=round(max((v for k,v in per),default=0),2)
  row['sys_core_mean_pct']=round(sum(v for k,v in per)/len(per),2) if per else 0
  row['sys_hot_core']=max(per,key=lambda x:x[1])[0] if per else ''
  clocks=results.get('cpu_mhz',{})
  vals=[v for k,v in clocks.items() if k!='_Total']
  row['cpu_clock_avg_mhz']=round(sum(vals)/len(vals),1) if vals else 0
  d=results.get('disk_busy',{}); q=results.get('disk_queue',{})
  row['sys_disk_busy_total_pct']=round(d.get('_Total',0),2)
  row['sys_disk_queue']=round(q.get('_Total',0),2)
  row.update(self.adl.read())
  self.last_time=t
  return row
