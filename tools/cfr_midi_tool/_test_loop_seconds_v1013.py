from gui import App
from midi_reader import MidiFile, MidiEvent

app=App()
app.withdraw()
m=MidiFile(
    0,480,1,
    [
        MidiEvent(0,0,0,"tempo",meta_type=0x51,a=500000),
        MidiEvent(4800,0,1,"end_of_track",meta_type=0x2f),
    ],
    [],
)
app.current_midi=m
app.loop_start_seconds_entry.configure(state="normal")
app.loop_start_seconds_var.set("4,237500")
app._apply_loop_seconds_entry()
print("seconds",f"{app.loop_start_var.get():.6f}")
print("field",app.loop_start_seconds_var.get())
print("tick",app._seconds_to_tick(app.loop_start_var.get()))
print("status",app.race_intro_status_var.get())
app.destroy()
