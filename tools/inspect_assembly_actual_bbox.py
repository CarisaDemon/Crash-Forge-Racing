from pathlib import Path
for p in [
Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\build\assets\mods\tracks\assembly_lane\model.obj"),
Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods\tracks\assembly_lane\model.obj")
]:
    lo=[1e99]*3; hi=[-1e99]*3; n=0
    if not p.exists():
        print("MISSING",p); continue
    for line in p.open(encoding="utf-8",errors="ignore"):
        a=line.split()
        if len(a)>=4 and a[0]=="v":
            v=list(map(float,a[1:4])); n+=1
            for i in range(3):
                lo[i]=min(lo[i],v[i]); hi[i]=max(hi[i],v[i])
    ext=[hi[i]-lo[i] for i in range(3)]
    print("\n",p)
    print("verts",n,"lo",lo,"hi",hi,"extent",ext)
    print("extent*1000",[e*1000 for e in ext])
    print("s16", [((int(max(1,e*1000))+32768)%65536)-32768 for e in ext])
