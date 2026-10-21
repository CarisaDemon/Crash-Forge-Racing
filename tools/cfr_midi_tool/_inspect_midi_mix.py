from midi_reader import read_midi
m=read_midi(r"C:\Users\pchabitacion\Music\CTR - Desert Palace.mid")
for ch in range(16):
    ev=[e for e in m.events if e.channel==ch and e.kind in ("volume","expression","pan","program_change")]
    if ev:
        print("CH",ch+1)
        for e in ev[:30]:
            print(e.tick,e.kind,e.a,e.b)
