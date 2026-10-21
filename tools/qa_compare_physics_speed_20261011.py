"""Compare per-30Hz-world-tick physics, not presentation frame time."""
from pathlib import Path
from collections import defaultdict
import csv,statistics,math
D=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug")
def load(fps):
    p=D/f"physics_speed_{fps}.csv"
    assert p.exists(),p
    with p.open(encoding="utf-8",errors="replace",newline="") as f:
        raw=[{k:int(v) for k,v in row.items()} for row in csv.DictReader(f)
             if row["level"]=="13" ]
    rows={}
    for r in raw:
        rows[(r["tick"],r["driver"])]=r
    print("CAP",fps,"records",len(raw),
          "distinct_simulation_ticks",len(set(r["tick"] for r in raw)),
          "bot_slots",sorted(set(r["driver"] for r in raw)))
    return rows
a=load(30)
b=load(200)
keys=sorted(set(a)&set(b))
fields=["speed","approx","base","fire","firecap","reserves","outside","class","px","py","pz","actions","kartstate"]
print("COMMON_LOGICAL_STATES",len(keys),
      "logical_ticks",len(set(t for t,_ in keys)))
if not keys:raise SystemExit("No comparable simulation ticks")
for f in fields:
    equal=sum(a[k][f]==b[k][f] for k in keys)
    mae=statistics.mean(abs(a[k][f]-b[k][f]) for k in keys)
    print("PARITY",f,"exact",equal,"total",len(keys),
          "exact_pct",round(100*equal/len(keys),2),"mean_absolute_difference",round(mae,3))
bad=[k for k in keys if a[k]["speed"]!=b[k]["speed"]]
if bad:
    for k in bad[:8]:
        print("SPEED_MISMATCH_FIRST",k,
              {f:a[k][f] for f in ("speed","approx","fire","reserves","class")},
              {f:b[k][f] for f in ("speed","approx","fire","reserves","class")})
for driver in sorted(set(i for _,i in keys)):
    sel=[k for k in keys if k[1]==driver]
    x=[a[k]["speed"] for k in sel];y=[b[k]["speed"] for k in sel]
    distx=[];disty=[]
    # QA logger samples the previous completed tick's snapshot, so compare
    # adjacent snapshots rather than currPos and prevPos within one row.
    for previous,k in zip(sel,sel[1:]):
        if k[0] != previous[0]+1: continue
        for arr,states in ((distx,a),(disty,b)):
            r,pr=states[k],states[previous]
            dx=(r["px"]-pr["px"])/256
            dz=(r["pz"]-pr["pz"])/256
            arr.append(math.hypot(dx,dz))
    print("DRIVER",driver,
          "sample_count",len(sel),
          "speedAvg30",round(statistics.mean(x),1),
          "speedAvg200",round(statistics.mean(y),1),
          "speedMax30",max(x),"speedMax200",max(y),
          "distanceTick30",round(statistics.mean(distx),3),
          "distanceTick200",round(statistics.mean(disty),3),
          "percentSpeedDiff",round(100*(statistics.mean(y)/statistics.mean(x)-1),2) if statistics.mean(x)>0 else "-")
if all(a[k][f]==b[k][f] for k in keys for f in fields):
    print("PHYSICS_PARITY_EXACT: YES")
else:print("PHYSICS_PARITY_EXACT: NO")
