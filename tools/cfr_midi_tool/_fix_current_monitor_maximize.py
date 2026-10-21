from pathlib import Path

p=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools\cfr_midi_tool\gui.py")
s=p.read_text(encoding="utf-8")

s=s.replace('APP_VERSION = "1.0.9"', 'APP_VERSION = "1.0.10"', 1)

old='''    def _toggle_maximize(self) -> None:
        if self._maximized:
            if self._restore_geometry:
                self.geometry(self._restore_geometry)
            self._maximized = False
            self.after(35, self._refresh_forge_background)
            self.after(45, self._apply_windows_app_style)
            return

        self._restore_geometry = self.geometry()
        try:
            import ctypes

            class RECT(ctypes.Structure):
                _fields_ = [
                    ("left", ctypes.c_long),
                    ("top", ctypes.c_long),
                    ("right", ctypes.c_long),
                    ("bottom", ctypes.c_long),
                ]

            rect = RECT()
            if ctypes.windll.user32.SystemParametersInfoW(
                0x0030, 0, ctypes.byref(rect), 0
            ):
                width = rect.right - rect.left
                height = rect.bottom - rect.top
                self.geometry(f"{width}x{height}+{rect.left}+{rect.top}")
            else:
                self.geometry(
                    f"{self.winfo_screenwidth()}x{self.winfo_screenheight()}+0+0"
                )
        except Exception:
            self.geometry(
                f"{self.winfo_screenwidth()}x{self.winfo_screenheight()}+0+0"
            )
        self._maximized = True
        self.after(35, self._refresh_forge_background)
        self.after(45, self._apply_windows_app_style)

'''
new='''    def _current_monitor_workarea(self) -> tuple[int, int, int, int] | None:
        """Return the work area of the monitor containing this window."""
        try:
            import ctypes

            class RECT(ctypes.Structure):
                _fields_ = [
                    ("left", ctypes.c_long),
                    ("top", ctypes.c_long),
                    ("right", ctypes.c_long),
                    ("bottom", ctypes.c_long),
                ]

            class MONITORINFO(ctypes.Structure):
                _fields_ = [
                    ("cbSize", ctypes.c_ulong),
                    ("rcMonitor", RECT),
                    ("rcWork", RECT),
                    ("dwFlags", ctypes.c_ulong),
                ]

            hwnd = self._native_hwnd()
            if not hwnd:
                return None

            user32 = ctypes.windll.user32
            MONITOR_DEFAULTTONEAREST = 0x00000002
            monitor = user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
            if not monitor:
                return None

            info = MONITORINFO()
            info.cbSize = ctypes.sizeof(MONITORINFO)

            if not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
                return None

            rect = info.rcWork
            return (
                int(rect.left),
                int(rect.top),
                int(rect.right),
                int(rect.bottom),
            )
        except Exception:
            return None

    def _toggle_maximize(self) -> None:
        if self._maximized:
            if self._restore_geometry:
                self.geometry(self._restore_geometry)
            self._maximized = False
            self.after(35, self._refresh_forge_background)
            self.after(45, self._apply_windows_app_style)
            return

        self.update_idletasks()
        self._restore_geometry = self.geometry()

        work = self._current_monitor_workarea()
        if work is not None:
            left, top, right, bottom = work
            width = max(1, right - left)
            height = max(1, bottom - top)
            self.geometry(f"{width}x{height}+{left}+{top}")
        else:
            # Fallback only if the monitor API is unavailable.
            self.geometry(
                f"{self.winfo_screenwidth()}x{self.winfo_screenheight()}+0+0"
            )

        self._maximized = True
        self.after(35, self._refresh_forge_background)
        self.after(45, self._apply_windows_app_style)

'''
if old not in s:
    raise SystemExit("maximize block not found")
s=s.replace(old,new,1)

p.write_text(s,encoding="utf-8")
print("current-monitor maximize fix applied")
