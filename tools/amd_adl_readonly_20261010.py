"""Read-only AMD GPU temperature, clocks, activity, voltage via official ADL.
ADL allocator callback retained until close; no OC or fan commands invoked.
"""
import ctypes,os
class ADLTemp(ctypes.Structure):
 _fields_=[('size',ctypes.c_int),('tempMilliC',ctypes.c_int)]
class ADLActivity(ctypes.Structure):
 _fields_=[('size',ctypes.c_int),('engineClock',ctypes.c_int),('memoryClock',ctypes.c_int),
    ('vddc',ctypes.c_int),('activityPct',ctypes.c_int),('perfLevel',ctypes.c_int),
    ('busSpeed',ctypes.c_int),('busLanes',ctypes.c_int),('maxBusLanes',ctypes.c_int),('reserved',ctypes.c_int)]
class ADLSensors:
 def __init__(self):
  self.enabled=False;self.error=None
  try:
   dll=r'C:\Windows\System32\atiadlxx.dll'
   if not os.path.exists(dll):raise FileNotFoundError(dll)
   self.dll=ctypes.CDLL(dll)
   self.msvcrt=ctypes.CDLL('msvcrt.dll')
   self.msvcrt.malloc.argtypes=[ctypes.c_size_t]
   self.msvcrt.malloc.restype=ctypes.c_void_p
   cbtype=ctypes.CFUNCTYPE(ctypes.c_void_p,ctypes.c_int)
   self.callback=cbtype(lambda n:self.msvcrt.malloc(n))
   self.dll.ADL_Main_Control_Create.argtypes=[cbtype,ctypes.c_int]
   self.dll.ADL_Main_Control_Create.restype=ctypes.c_int
   r=self.dll.ADL_Main_Control_Create(self.callback,1)
   if r!=0:raise RuntimeError('ADL_Main_Control_Create code '+str(r))
   n=ctypes.c_int()
   self.dll.ADL_Adapter_NumberOfAdapters_Get.argtypes=[ctypes.POINTER(ctypes.c_int)]
   if self.dll.ADL_Adapter_NumberOfAdapters_Get(ctypes.byref(n))!=0 or n.value<=0:
    raise RuntimeError('no AMD adapter')
   self.adapter=0 # AMD ADL enumerates multiple logical views of same Radeon RX 570
   self.dll.ADL_Overdrive5_Temperature_Get.argtypes=[
    ctypes.c_int,ctypes.c_int,ctypes.POINTER(ADLTemp)]
   self.dll.ADL_Overdrive5_CurrentActivity_Get.argtypes=[
    ctypes.c_int,ctypes.POINTER(ADLActivity)]
   self.enabled=True
  except Exception as e:self.error=str(e)
 def read(self):
  if not self.enabled:return {}
  result={}
  t=ADLTemp();t.size=ctypes.sizeof(t)
  try:
   if self.dll.ADL_Overdrive5_Temperature_Get(self.adapter,0,ctypes.byref(t))==0 and t.tempMilliC>0:
    result['gpu_temp_c']=round(t.tempMilliC/1000,2)
   a=ADLActivity();a.size=ctypes.sizeof(a)
   if self.dll.ADL_Overdrive5_CurrentActivity_Get(self.adapter,ctypes.byref(a))==0:
    result['gpu_core_clock_mhz']=round(a.engineClock/100,2)
    result['gpu_memory_clock_mhz']=round(a.memoryClock/100,2)
    result['gpu_activity_adl_pct']=a.activityPct
    result['gpu_voltage_mv']=a.vddc
  except Exception as e:self.error=str(e)
  return result
 def close(self):
  if self.enabled:
   try:self.dll.ADL_Main_Control_Destroy()
   except:pass
   self.enabled=False
