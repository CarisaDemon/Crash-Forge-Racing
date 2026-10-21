"""Send a Mods-button click ONLY to a verified CF:R QA window.
No actual global cursor movement, keyboard input, or focus stealing.
Windows messages are posted solely to window owned by provided PID.
"""
import ctypes,sys,time
from ctypes import wintypes
if len(sys.argv)!=2:raise SystemExit("Usage: click_mods_no_global_input.py <pid>")
pid=int(sys.argv[1])
user32=ctypes.WinDLL("user32",use_last_error=True)
winEnum=user32.EnumWindows
winEnum.argtypes=[ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM),wintypes.LPARAM]
getpid=user32.GetWindowThreadProcessId
getpid.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
getpid.restype=wintypes.DWORD
vis=user32.IsWindowVisible
vis.argtypes=[wintypes.HWND]
vis.restype=wintypes.BOOL
getrect=user32.GetClientRect
getrect.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.RECT)]
getrect.restype=wintypes.BOOL
gettitle=user32.GetWindowTextW
gettitle.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
gettitle.restype=ctypes.c_int
post=user32.PostMessageW
post.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
post.restype=wintypes.BOOL
wnd=[]
CALLBACK=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
def cb(hwnd,other):
    id=wintypes.DWORD()
    getpid(hwnd,ctypes.byref(id))
    if id.value==pid and vis(hwnd):
        rect=wintypes.RECT()
        if getrect(hwnd,ctypes.byref(rect)):
            title=ctypes.create_unicode_buffer(256)
            gettitle(hwnd,title,256)
            w=rect.right-rect.left;h=rect.bottom-rect.top
            if w>=640 and h>=360:
                wnd.append((hwnd,w,h,title.value))
    return 1
callback=CALLBACK(cb)
for t in range(85):
    wnd.clear()
    winEnum(callback,0)
    if wnd:break
    time.sleep(0.25)
if len(wnd)!=1:raise SystemExit(f"Expected one QA game window PID {pid}, found {wnd}")
hwnd,w,h,title=wnd[0]
print("TARGET hwnd=%s pid=%d title=%r client=%dx%d" %(hex(hwnd),pid,title,w,h),flush=True)
# Mods button is PSX x=442..506 y=190..210 (logical 512x216).
# WindowToPSX applies presentation viewport. At desktop 16:9 this fills
# window. Use x=472 y=200. No real input cursor or other window changed.
x=round(w*472/512)
y=round(h*200/216)
l=(y<<16)|x
time.sleep(5)
for typ,flags in [(0x200,0),(0x201,1),(0x202,0)]:
    if not post(hwnd,typ,flags,l):
        raise OSError(ctypes.get_last_error(),"PostMessageW failed")
    time.sleep(0.07 if typ==0x201 else 0.035)
print("POSTED MODS click to QA window only at client (%d,%d); no global input"% (x,y),flush=True)
