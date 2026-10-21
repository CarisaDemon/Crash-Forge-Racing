from pathlib import Path
import csv
from collections import Counter
root=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug")
def load(c):
 with (root/f"physics_speed_{c}.csv").open(newline="",encoding="utf8",errors="replace") as f:
  return {(int(row["tick"]),int(row["driver"])):row for row in csv.DictReader(f) if row["level"]=="13"}
a=load(30);b=load(200)
fields=["speed","approx","fire","reserves","px","py","pz","actions"]
for shift in range(-12,13):
 keys=[k for k in b if (k[0]+shift,k[1]) in a]
 if not keys:continue
 summary={}
 for field in fields:
  num=sum(a[(k[0]+shift,k[1])][field]==b[k][field] for k in keys)
  summary[field]=round(100*num/len(keys),2)
 print("SHIFT",shift,"common",len(keys),"pct",summary)
print("SAMPLES")
for t in range(739,756):
 aa=a.get((t,0));bb=b.get((t,0))
 print(t,"30",aa and (aa["speed"],aa["px"],aa["pz"],aa["frame"]),"200",bb and (bb["speed"],bb["px"],bb["pz"],bb["frame"]))
