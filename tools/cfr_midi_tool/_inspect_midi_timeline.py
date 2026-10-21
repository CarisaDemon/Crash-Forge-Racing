from midi_reader import read_midi
m=read_midi(r"C:\Users\pchabitacion\Music\CTR - Desert Palace.mid")
tempo=500000
last_tick=0
sec=0.0
for e in m.events:
    dt=e.tick-last_tick
    if dt:
        sec += dt*tempo/(1_000_000*m.ticks_per_quarter)
        last_tick=e.tick
    if e.kind=="tempo" and e.a:
        tempo=e.a
    if e.kind=="note_on" and sec<12:
        print(f"{sec:7.3f}s ch{e.channel+1:02d} note={e.a} vel={e.b}")
print("duration",sec)
