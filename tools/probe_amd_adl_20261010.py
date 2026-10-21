"""Read-only AMD ADL sensor probe. Never changes GPU settings."""
import ctypes,os
dll=r'C:\Windows\System32\atiadlxx.dll'
if not os.path.exists(dll):raise SystemExit('ADL_DLL_NOT_FOUND')
lib=ctypes.CDLL(dll)
names=['ADL_Main_Control_Create','ADL_Main_Control_Destroy','ADL_Adapter_NumberOfAdapters_Get','ADL_Overdrive_Caps','ADL_Overdrive5_Temperature_Get','ADL_Overdrive5_CurrentActivity_Get','ADL2_Main_Control_Create','ADL2_OverdriveN_Temperature_Get','ADL2_OverdriveN_PerformanceStatus_Get']
for n in names:print('API',n,hasattr(lib,n),flush=True)
callback_type=ctypes.CFUNCTYPE(ctypes.c_void_p,ctypes.c_int)
crt=ctypes.CDLL('msvcrt.dll');crt.malloc.argtypes=[ctypes.c_size_t];crt.malloc.restype=ctypes.c_void_p
cb=callback_type(lambda n:crt.malloc(n))
fn=lib.ADL_Main_Control_Create;fn.argtypes=[callback_type,ctypes.c_int];fn.restype=ctypes.c_int
r=fn(cb,1)
print('ADL_CREATE',r,flush=True)
if r==0:
 try:
  n=ctypes.c_int();lib.ADL_Adapter_NumberOfAdapters_Get.argtypes=[ctypes.POINTER(ctypes.c_int)]
  rc=lib.ADL_Adapter_NumberOfAdapters_Get(ctypes.byref(n))
  print('ADAPTER_COUNT',rc,n.value,flush=True)
  class ADLTemp(ctypes.Structure):
   _fields_=[('size',ctypes.c_int),('tempMilliC',ctypes.c_int)]
  class ADLActivity(ctypes.Structure):
   _fields_=[('size',ctypes.c_int),('engineClock',ctypes.c_int),('memoryClock',ctypes.c_int),
    ('vddc',ctypes.c_int),('activityPct',ctypes.c_int),('perfLevel',ctypes.c_int),
    ('busSpeed',ctypes.c_int),('busLanes',ctypes.c_int),('maxBusLanes',ctypes.c_int),('reserved',ctypes.c_int)]
  for i in range(min(max(n.value,0),8)):
   supported=ctypes.c_int();enabled=ctypes.c_int();version=ctypes.c_int()
   if hasattr(lib,'ADL_Overdrive_Caps'):
    lib.ADL_Overdrive_Caps.argtypes=[ctypes.c_int,ctypes.POINTER(ctypes.c_int),ctypes.POINTER(ctypes.c_int),ctypes.POINTER(ctypes.c_int)]
    print('OVERCAPS',i,lib.ADL_Overdrive_Caps(i,ctypes.byref(supported),ctypes.byref(enabled),ctypes.byref(version)),supported.value,enabled.value,version.value,flush=True)
   if hasattr(lib,'ADL_Overdrive5_Temperature_Get'):
    t=ADLTemp(ctypes.sizeof(ADLTemp),0)
    lib.ADL_Overdrive5_Temperature_Get.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.POINTER(ADLTemp)]
    print('TEMP',i,lib.ADL_Overdrive5_Temperature_Get(i,0,ctypes.byref(t)),t.tempMilliC/1000,flush=True)
   if hasattr(lib,'ADL_Overdrive5_CurrentActivity_Get'):
    a=ADLActivity();a.size=ctypes.sizeof(a)
    lib.ADL_Overdrive5_CurrentActivity_Get.argtypes=[ctypes.c_int,ctypes.POINTER(ADLActivity)]
    print('ACTIVITY',i,lib.ADL_Overdrive5_CurrentActivity_Get(i,ctypes.byref(a)),a.engineClock/100,a.memoryClock/100,a.activityPct,a.vddc,flush=True)
 finally:
  lib.ADL_Main_Control_Destroy()
