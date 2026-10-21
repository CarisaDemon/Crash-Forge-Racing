"""Gracefully close only windows owned by the exact QA process ID."""
import ctypes,sys
from ctypes import wintypes
pid=int(sys.argv[1])
user32=ctypes.windll.user32
getpid=user32.GetWindowThreadProcessId
getpid.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
getpid.restype=wintypes.DWORD
gettitle=user32.GetWindowTextW
gettitle.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
gettitle.restype=ctypes.c_int
isvisible=user32.IsWindowVisible
isvisible.argtypes=[wintypes.HWND];isvisible.restype=wintypes.BOOL
post=user32.PostMessageW
post.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
post.restype=wintypes.BOOL
@ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
def cb(hwnd,lparam):
    proc=wintypes.DWORD()
    getpid(hwnd,ctypes.byref(proc))
    if proc.value!=pid or not isvisible(hwnd):return True
    title=ctypes.create_unicode_buffer(256)
    gettitle(hwnd,title,256)
    if not ("CTR" in title.value or "Crash" in title.value):
        print("Ignoring non-game window of QA PID",pid,repr(title.value),flush=True)
        return True
    print("WM_CLOSE owned game window",pid,hex(hwnd),repr(title.value),
          "posted",bool(post(hwnd,0x0010,0,0)),flush=True)
    return True
user32.EnumWindows(cb,0)
