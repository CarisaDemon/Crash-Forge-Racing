from pathlib import Path
import csv,collections
base=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf")
dirs=sorted((x for x in base.iterdir() if x.is_dir()),key=lambda p:p.stat().st_mtime,reverse=True)[:12]
for d in dirs:
 p=d/"frame_times.csv"
 if not p.exists():continue
 counts=collections.Counter()
 agg=collections.defaultdict(lambda:[0,0.,0,0])
 prev={}
 with p.open(encoding="utf8",errors="replace",newline="") as f:
  for r in csv.DictReader(f):
   try:
    cap=int(r["target_fps"]);lv=int(r["level_id"]);mode=int(r["game_mode1"]);loading=int(r["loading_stage"]);demo=int(r["bool_demo_mode"])
    timer=int(r["timer"]);dt=float(r["total_ms"]);frame=int(r["frame_index"])
   except (ValueError,KeyError):continue
   counts[cap]+=1
   k=(cap,lv,mode,demo)
   if (lv not in range(0,18)) or loading!=-1:continue
   last=prev.get(k)
   if last and frame-last[0]==1 and 0 <= timer-last[1]<=8:
    stat=agg[k]
    stat[0]+=max(0,timer-last[1])
    stat[1]+=dt
    stat[2]+=1
   prev[k]=(frame,timer)
 active={k:v for k,v in agg.items() if v[2]>=25}
 if not active:continue
 print("PERF",d.name,"cap_counts",counts,flush=True)
 for k,v in sorted(active.items(),key=lambda e:e[1][2],reverse=True)[:20]:
  print("LEVEL CAP",k,"logicalTicks",v[0],"realMs",round(v[1],1),"n",v[2],"ticks_per_second",round(1000*v[0]/v[1],2) if v[1] else None,flush=True)
