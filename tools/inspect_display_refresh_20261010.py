"""Read Windows active display mode via user32 EnumDisplaySettingsW.
READ ONLY. No configuration or windows are changed.
"""
import ctypes
from ctypes import wintypes
class POINTL(ctypes.Structure):
    _fields_=[("x",wintypes.LONG),("y",wintypes.LONG)]
class DMDisplay(ctypes.Structure):
    _fields_=[("position",POINTL),("orientation",wintypes.DWORD),
              ("fixed_output",wintypes.DWORD)]
class DEVMODEW(ctypes.Structure):
    _fields_=[("dmDeviceName",wintypes.WCHAR*32),("dmSpecVersion",wintypes.WORD),
     ("dmDriverVersion",wintypes.WORD),("dmSize",wintypes.WORD),
     ("dmDriverExtra",wintypes.WORD),("dmFields",wintypes.DWORD),
     ("display",DMDisplay),("dmColor",wintypes.SHORT),
     ("dmDuplex",wintypes.SHORT),("dmYResolution",wintypes.SHORT),
     ("dmTTOption",wintypes.SHORT),("dmCollate",wintypes.SHORT),
     ("dmFormName",wintypes.WCHAR*32),("dmLogPixels",wintypes.WORD),
     ("dmBitsPerPel",wintypes.DWORD),("dmPelsWidth",wintypes.DWORD),
     ("dmPelsHeight",wintypes.DWORD),("dmDisplayFlags",wintypes.DWORD),
     ("dmDisplayFrequency",wintypes.DWORD),("dmICMMethod",wintypes.DWORD),
     ("dmICMIntent",wintypes.DWORD),("dmMediaType",wintypes.DWORD),
     ("dmDitherType",wintypes.DWORD),("dmReserved1",wintypes.DWORD),
     ("dmReserved2",wintypes.DWORD),("dmPanningWidth",wintypes.DWORD),
     ("dmPanningHeight",wintypes.DWORD)]
class DISPLAY_DEVICEW(ctypes.Structure):
    _fields_=[("cb",wintypes.DWORD),("DeviceName",wintypes.WCHAR*32),
    ("DeviceString",wintypes.WCHAR*128),("StateFlags",wintypes.DWORD),
    ("DeviceID",wintypes.WCHAR*128),("DeviceKey",wintypes.WCHAR*128)]
user32=ctypes.WinDLL("user32",use_last_error=True)
enum_device=user32.EnumDisplayDevicesW
enum_device.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,ctypes.POINTER(DISPLAY_DEVICEW),wintypes.DWORD]
enum_device.restype=wintypes.BOOL
enum_settings=user32.EnumDisplaySettingsW
enum_settings.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,ctypes.POINTER(DEVMODEW)]
enum_settings.restype=wintypes.BOOL
print("DEVMODEW bytes=",ctypes.sizeof(DEVMODEW),"DISPLAY_DEVICEW bytes=",ctypes.sizeof(DISPLAY_DEVICEW))
for i in range(16):
    dev=DISPLAY_DEVICEW()
    dev.cb=ctypes.sizeof(dev)
    if not enum_device(None,i,ctypes.byref(dev),0):break
    mode=DEVMODEW()
    mode.dmSize=ctypes.sizeof(mode)
    ok=enum_settings(dev.DeviceName,0xFFFFFFFF,ctypes.byref(mode))
    print("ADAPTER",i,dev.DeviceName,dev.DeviceString,
          "attached",bool(dev.StateFlags&1),"primary",bool(dev.StateFlags&4),
          "active",ok,
          "mode",f"{mode.dmPelsWidth}x{mode.dmPelsHeight}@{mode.dmDisplayFrequency}Hz" if ok else "unknown",
          "position",f"({mode.display.position.x},{mode.display.position.y})" if ok else "")
