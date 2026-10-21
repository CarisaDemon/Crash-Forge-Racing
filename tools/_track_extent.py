from pathlib import Path
p=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\build\assets\mods\tracks\assembly_lane\model.obj")
lo=[1e99,1e99,1e99]; hi=[-1e99,-1e99,-1e99]; n=0
for line in p.open(encoding="utf-8",errors="ignore"):
    s=line.split()
    if len(s)>=4 and s[0]=="v":
        q=list(map(float,s[1:4])); n+=1
        for i in range(3):
            lo[i]=min(lo[i],q[i]); hi[i]=max(hi[i],q[i])
print("vertices",n)
print("lo",lo)
print("hi",hi)
print("extent",[hi[i]-lo[i] for i in range(3)])
