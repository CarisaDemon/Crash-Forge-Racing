"""Bot profile per-slot cost and actual loadout from the game's bot_profile.csv.
Does not claim GPU-per-bot timing; CPU stages are measured.
"""
import csv,statistics,re,sys
from pathlib import Path
from collections import defaultdict,Counter
qa=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010")
if len(sys.argv)>1:
    session=Path(sys.argv[1])
else:
    sessions=sorted((qa/"debug"/"perf").glob("*/bot_profile.csv"),
        key=lambda p:p.stat().st_mtime,reverse=True)
    if not sessions:raise SystemExit("No bot profile found")
    session=sessions[0].parent
csv_file=session/"bot_profile.csv"
runlog=qa/"debug"/"qa_sweeps"/"baseline_runtime.log"
if not runlog.exists():runlog=qa/"Crash Team Racing.log"
log=runlog.read_text(encoding="utf-8",errors="replace") if runlog.exists() else ""
first=re.search(r"measurement started at profiler frame=(\d+)",log)
result=re.search(r"\[PERF TEST\] RESULT frames=(\d+)",log)
low=int(first.group(1)) if first else 0
high=low+int(result.group(1)) if first and result else 1000000000
names={}
for line in log.splitlines():
    if "[BOTLOADOUT LIVE]" in line:
        match=re.search(r"bot=(\d+) character=(\d+)\(([^)]*)\) kart=(-?\d+)\(([^)]*)\) wheels=(-?\d+)\(([^)]*)\) color=(\d+)",line)
        if match:names[int(match.group(1))]=(match.group(3),match.group(5),match.group(7),match.group(8))
rows=defaultdict(list)
with csv_file.open(encoding="utf-8-sig",newline="") as f:
    reader=csv.DictReader(f)
    for r in reader:
        frame=int(r["frame"])
        if low<=frame<high:rows[int(r["driver_id"])].append(r)
print("SESSION:",session,"total_frames",sum(map(len,rows.values())),"window",low,high)
print("BOT CPU includes individual AI thread tick + body/kart render preparation.")
print("GPU draw time/VRAM cannot be assigned to an individual bot from batched draws.\n")
for bot in sorted(rows):
    a=rows[bot]; n=len(a)
    ai=[float(v["ai_cpu_ms"]) for v in a]
    rd=[float(v["render_cpu_ms"]) for v in a]
    costs=[x+y for x,y in zip(ai,rd)]
    sortcosts=sorted(costs)
    p95=sortcosts[min(len(sortcosts)-1,int(.95*len(sortcosts)))]
    kinds=Counter((v["character_id"],v["kart_id"],v["wheels_id"],v["kart_color"]) for v in a)
    name=names.get(bot,("unknown","unknown","unknown","unknown"))
    print("BOT %d / loadout=%s/%s/%s color=%s IDcounts=%s"%(bot,*name,kinds.most_common(1)))
    print("  %d active frames AI avg %.5fms max %.5fms calls/frame %.2f"%(n,statistics.mean(ai),max(ai),statistics.mean(int(v["ai_calls"]) for v in a)))
    print("  renderCPU avg %.5fms max %.5fms calls/frame %.2f"%(statistics.mean(rd),max(rd),statistics.mean(int(v["render_calls"]) for v in a)))
    print("  total avg %.5fms p95 %.5fms max %.5fms"%(statistics.mean(costs),p95,max(costs)))
tot=sum(statistics.mean([float(v["ai_cpu_ms"])+float(v["render_cpu_ms"]) for v in a]) for a in rows.values())
print("\nSUM all bots avg AI+renderCPU %.5fms/frame (average active frames per bot differ)"%tot)
print("WARNING CPU profiler adds overhead; compare A/B with bot_profile disabled to assess impact.")
