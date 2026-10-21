from pathlib import Path
p=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods\tracks\assembly_lane\model.obj")
lo=[1e99]*3;hi=[-1e99]*3
for l in p.open(encoding="utf-8",errors="ignore"):
 s=l.split()
 if len(s)>=4 and s[0]=="v":
  q=list(map(float,s[1:4]))
  for i in range(3): lo[i]=min(lo[i],q[i]);hi[i]=max(hi[i],q[i])
ext=[hi[i]-lo[i] for i in range(3)]
def s16(n):
 n=int(max(1,n)) & 0xffff
 return n-0x10000 if n>=0x8000 else n
print("lo",lo)
print("hi",hi)
print("extent",ext)
print("extent*1000",[e*1000 for e in ext])
print("stored s16",[s16(e*1000) for e in ext])
