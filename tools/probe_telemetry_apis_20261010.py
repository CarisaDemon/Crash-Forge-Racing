import win32pdh,win32api,win32con,win32process,os,time,ctypes
print("WIN32 API:")
h=win32api.OpenProcess(win32con.PROCESS_QUERY_INFORMATION|win32con.PROCESS_VM_READ,False,os.getpid())
for name,fn in [("memory",win32process.GetProcessMemoryInfo),("times",win32process.GetProcessTimes),("io",win32process.GetProcessIoCounters)]:
 try:print(name,fn(h))
 except Exception as e:print(name,"ERROR",repr(e))
print("PDH API:")
for path in [r'\GPU Engine(*)\Utilization Percentage',r'\GPU Process Memory(*)\Dedicated Usage',r'\GPU Adapter Memory(*)\Dedicated Usage',r'\GPU Local Adapter Memory(*)\Local Usage']:
 try:
  q=win32pdh.OpenQuery();c=win32pdh.AddCounter(q,path);win32pdh.CollectQueryData(q);time.sleep(0.1);win32pdh.CollectQueryData(q)
  a=win32pdh.GetFormattedCounterArray(c,win32pdh.PDH_FMT_DOUBLE if "Utilization" in path else win32pdh.PDH_FMT_LARGE)
  print(path,type(a).__name__,len(a),list(a.items())[:3] if isinstance(a,dict) else list(a)[:3]);win32pdh.CloseQuery(q)
 except Exception as e:print(path,"ERROR",repr(e))
