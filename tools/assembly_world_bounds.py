from pathlib import Path
p=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods\tracks\assembly_lane\model.obj")
lo=[1e30]*3; hi=[-1e30]*3
for line in p.open(encoding="utf-8",errors="ignore"):
    if line.startswith("v "):
        a=line.split()
        q=[float(a[1]),float(a[2]),float(a[3])]
        for i in range(3):
            lo[i]=min(lo[i],q[i]); hi[i]=max(hi[i],q[i])
ext=[hi[i]-lo[i] for i in range(3)]
# Same loader math (all extents under 32 due preprocess)
mh=[int(max(1,e*1000)) for e in ext]
factor=[1016*4*mh[i]/(4096*ext[i]) for i in range(3)]
wlo=[lo[i]*factor[i] for i in range(3)]
whi=[hi[i]*factor[i] for i in range(3)]
print("obj lo",lo)
print("obj hi",hi)
print("extent",ext)
print("mh",mh)
print("factor",factor)
print("world lo",wlo)
print("world hi",whi)
print("world extent",[whi[i]-wlo[i] for i in range(3)])
