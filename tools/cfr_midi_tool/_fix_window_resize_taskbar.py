from pathlib import Path

p = Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools\cfr_midi_tool\gui.py")
s = p.read_text(encoding="utf-8")

s = s.replace('APP_VERSION = "1.0.8"', 'APP_VERSION = "1.0.9"', 1)

old = '''        self._drag_offset_x = 0
        self._drag_offset_y = 0
        self.overrideredirect(True)
        self._setup_style()
        self._install_forge_background()
        self._build_window_chrome()
'''
new = '''        self._drag_offset_x = 0
        self._drag_offset_y = 0
        self._forge_background_resize_job = None
        self._forge_background_size = (0, 0)
        self.overrideredirect(True)
        self._setup_style()
        self._install_forge_background()
        self._build_window_chrome()
        self.bind("<Configure>", self._on_root_configure, add="+")
        self.after(40, self._apply_windows_app_style)
        self.after(70, self._refresh_forge_background)
'''
if old not in s:
    raise SystemExit("init marker not found")
s = s.replace(old, new, 1)

start = s.index("    def _install_forge_background(self) -> None:\n")
end = s.index("    def _build_window_chrome(self) -> None:\n", start)
new_bg = '''    def _install_forge_background(self) -> None:
        self._forge_background_photo = None
        self._forge_background_label = None
        self._forge_background_source = None

        if Image is None or ImageTk is None or not FORGE_BACKGROUND.is_file():
            return

        try:
            self._forge_background_source = Image.open(FORGE_BACKGROUND).convert("RGB")
            initial = self._forge_background_source.resize(
                (1200, 800),
                Image.Resampling.LANCZOS,
            )
            self._forge_background_photo = ImageTk.PhotoImage(initial)
            self._forge_background_size = (1200, 800)
            self._forge_background_label = tk.Label(
                self,
                image=self._forge_background_photo,
                bg=BG,
                bd=0,
                highlightthickness=0,
            )
            self._forge_background_label.place(
                x=0, y=0, relwidth=1, relheight=1
            )
            self._forge_background_label.lower()
        except Exception:
            self._forge_background_photo = None
            self._forge_background_label = None
            self._forge_background_source = None

    def _on_root_configure(self, event) -> None:
        if event.widget is not self:
            return

        if self._forge_background_resize_job is not None:
            try:
                self.after_cancel(self._forge_background_resize_job)
            except Exception:
                pass

        self._forge_background_resize_job = self.after(
            55, self._refresh_forge_background
        )

    def _refresh_forge_background(self) -> None:
        self._forge_background_resize_job = None

        if (
            self._forge_background_source is None
            or ImageTk is None
            or self._forge_background_label is None
        ):
            return

        try:
            width = max(1, int(self.winfo_width()))
            height = max(1, int(self.winfo_height()))
        except Exception:
            return

        target = (width, height)
        if target == self._forge_background_size:
            return

        try:
            resized = self._forge_background_source.resize(
                target,
                Image.Resampling.LANCZOS,
            )
            self._forge_background_photo = ImageTk.PhotoImage(resized)
            self._forge_background_label.configure(
                image=self._forge_background_photo,
                bg=BG,
            )
            self._forge_background_size = target
            self._forge_background_label.place(
                x=0, y=0, relwidth=1, relheight=1
            )
            self._forge_background_label.lower()
        except Exception:
            pass

'''
s = s[:start] + new_bg + s[end:]

old = '''    def _minimize_window(self) -> None:
        self.overrideredirect(False)
        self.iconify()
        self.after(120, self._restore_borderless_after_minimize)

    def _restore_borderless_after_minimize(self) -> None:
        if self.state() == "normal":
            self.overrideredirect(True)
            return
        self.after(120, self._restore_borderless_after_minimize)

'''
new = '''    def _native_hwnd(self) -> int:
        try:
            import ctypes

            hwnd = int(self.winfo_id())
            root = int(ctypes.windll.user32.GetAncestor(hwnd, 2))
            return root or hwnd
        except Exception:
            return 0

    def _apply_windows_app_style(self) -> None:
        """Keep the borderless Forge window visible in taskbar / Alt+Tab."""
        try:
            import ctypes

            hwnd = self._native_hwnd()
            if not hwnd:
                self.after(120, self._apply_windows_app_style)
                return

            user32 = ctypes.windll.user32
            GWL_EXSTYLE = -20
            WS_EX_TOOLWINDOW = 0x00000080
            WS_EX_APPWINDOW = 0x00040000
            SWP_NOSIZE = 0x0001
            SWP_NOMOVE = 0x0002
            SWP_NOZORDER = 0x0004
            SWP_NOACTIVATE = 0x0010
            SWP_FRAMECHANGED = 0x0020

            ex_style = int(user32.GetWindowLongW(hwnd, GWL_EXSTYLE))
            ex_style = (ex_style | WS_EX_APPWINDOW) & ~WS_EX_TOOLWINDOW
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style)
            user32.SetWindowPos(
                hwnd,
                0,
                0,
                0,
                0,
                0,
                SWP_NOSIZE
                | SWP_NOMOVE
                | SWP_NOZORDER
                | SWP_NOACTIVATE
                | SWP_FRAMECHANGED,
            )
        except Exception:
            pass

    def _minimize_window(self) -> None:
        # Tk iconify() cannot reliably minimize an overrideredirect window and
        # toggling overrideredirect causes Windows to recreate it as a
        # WS_EX_TOOLWINDOW (no taskbar button). Minimize the native HWND
        # directly instead, preserving the Forge borderless chrome.
        try:
            import ctypes

            hwnd = self._native_hwnd()
            if hwnd:
                self._apply_windows_app_style()
                ctypes.windll.user32.ShowWindow(hwnd, 6)  # SW_MINIMIZE
                return
        except Exception:
            pass

        # Safe fallback for non-Windows environments.
        try:
            self.iconify()
        except tk.TclError:
            pass

'''
if old not in s:
    raise SystemExit("minimize marker not found")
s = s.replace(old, new, 1)

# Refresh background after maximize/restore geometry changes.
old = '''            self._maximized = False
            return
'''
new = '''            self._maximized = False
            self.after(35, self._refresh_forge_background)
            self.after(45, self._apply_windows_app_style)
            return
'''
if old not in s:
    raise SystemExit("restore maximize marker not found")
s = s.replace(old, new, 1)

old = '''        self._maximized = True

    def _native_hwnd(self) -> int:
'''
new = '''        self._maximized = True
        self.after(35, self._refresh_forge_background)
        self.after(45, self._apply_windows_app_style)

    def _native_hwnd(self) -> int:
'''
if old not in s:
    raise SystemExit("maximized marker not found")
s = s.replace(old, new, 1)

p.write_text(s, encoding="utf-8")
print("CSEQ resize/taskbar fix applied")
