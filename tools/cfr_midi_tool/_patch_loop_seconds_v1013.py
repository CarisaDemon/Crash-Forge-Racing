from pathlib import Path

p=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools\cfr_midi_tool\gui.py")
s=p.read_text(encoding="utf-8")

s=s.replace('APP_VERSION = "1.0.12"','APP_VERSION = "1.0.13"',1)

old='''        self.loop_start_var = tk.DoubleVar(value=0.0)
        self.loop_start_text_var = tk.StringVar(value="Loop start: 0:00.000 / 0:00.000")
'''
new='''        self.loop_start_var = tk.DoubleVar(value=0.0)
        self.loop_start_seconds_var = tk.StringVar(value="0.000000")
        self.loop_start_text_var = tk.StringVar(value="Loop start: 0:00.000 / 0:00.000")
'''
if old not in s:
    raise SystemExit("init loop vars marker missing")
s=s.replace(old,new,1)

old='''        ttk.Label(
            intro_row,
            text="Marker optional; the LOOP START slider below controls where the repeating section begins.",
            style="Muted.TLabel",
        ).pack(side="right")
'''
new='''        ttk.Label(
            intro_row,
            text="Marker optional; use the LOOP START slider or type exact seconds below.",
            style="Muted.TLabel",
        ).pack(side="right")
'''
if old not in s:
    raise SystemExit("intro help marker missing")
s=s.replace(old,new,1)

old='''        self.loop_start_scale.pack(side="left", fill="x", expand=True, padx=(12, 12))
        ttk.Label(
            loop_row,
            textvariable=self.loop_start_text_var,
            style="Muted.TLabel",
            width=46,
        ).pack(side="right")
'''
new='''        self.loop_start_scale.pack(side="left", fill="x", expand=True, padx=(12, 10))

        exact_box = ttk.Frame(loop_row, style="Panel.TFrame")
        exact_box.pack(side="left", padx=(0, 10))
        ttk.Label(
            exact_box,
            text="SECONDS",
            style="Muted.TLabel",
        ).pack(side="left", padx=(0, 6))
        self.loop_start_seconds_entry = ttk.Entry(
            exact_box,
            textvariable=self.loop_start_seconds_var,
            width=12,
            justify="right",
            state="disabled",
        )
        self.loop_start_seconds_entry.pack(side="left")
        self.loop_start_seconds_entry.bind(
            "<Return>",
            self._apply_loop_seconds_entry,
            add="+",
        )
        self.loop_start_seconds_entry.bind(
            "<FocusOut>",
            self._apply_loop_seconds_entry,
            add="+",
        )

        ttk.Label(
            loop_row,
            textvariable=self.loop_start_text_var,
            style="Muted.TLabel",
            width=46,
        ).pack(side="right")
'''
if old not in s:
    raise SystemExit("loop row marker missing")
s=s.replace(old,new,1)

old='''    def _on_loop_slider(self, value: str | float) -> None:
        if self.current_midi is None:
            return

        last_tick = max((int(e.tick) for e in self.current_midi.events), default=0)
        total_seconds = self._tick_to_seconds(last_tick)
        try:
            seconds = float(value)
        except (TypeError, ValueError):
            seconds = 0.0
        seconds = max(0.0, min(total_seconds, seconds))

        if abs(float(self.loop_start_var.get()) - seconds) > 0.0005:
            self.loop_start_var.set(seconds)

        tick = self._seconds_to_tick(seconds)
'''
new='''    def _apply_loop_seconds_entry(self, _event=None) -> None:
        if self.current_midi is None:
            return

        raw = self.loop_start_seconds_var.get().strip().replace(",", ".")
        try:
            seconds = float(raw)
        except (TypeError, ValueError):
            self.bell()
            self.loop_start_seconds_var.set(
                f"{float(self.loop_start_var.get()):.6f}"
            )
            return

        last_tick = max(
            (int(e.tick) for e in self.current_midi.events),
            default=0,
        )
        total_seconds = self._tick_to_seconds(last_tick)
        seconds = max(0.0, min(total_seconds, seconds))

        self.loop_start_var.set(seconds)
        self._on_loop_slider(seconds)

    def _on_loop_slider(self, value: str | float) -> None:
        if self.current_midi is None:
            return

        last_tick = max((int(e.tick) for e in self.current_midi.events), default=0)
        total_seconds = self._tick_to_seconds(last_tick)
        try:
            seconds = float(value)
        except (TypeError, ValueError):
            seconds = 0.0
        seconds = max(0.0, min(total_seconds, seconds))

        if abs(float(self.loop_start_var.get()) - seconds) > 0.0005:
            self.loop_start_var.set(seconds)

        self.loop_start_seconds_var.set(f"{seconds:.6f}")

        tick = self._seconds_to_tick(seconds)
'''
if old not in s:
    raise SystemExit("loop slider function marker missing")
s=s.replace(old,new,1)

old='''        self.loop_start_scale.configure(
            to=max(0.001, total_seconds),
            state="normal",
        )
'''
new='''        self.loop_start_scale.configure(
            to=max(0.001, total_seconds),
            state="normal",
        )
        self.loop_start_seconds_entry.configure(state="normal")
'''
if old not in s:
    raise SystemExit("loop scale enable marker missing")
s=s.replace(old,new,1)

p.write_text(s,encoding="utf-8")
print("loop exact-seconds control applied; v1.0.13")
