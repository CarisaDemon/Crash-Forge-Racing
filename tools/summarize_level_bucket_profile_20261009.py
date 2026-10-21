from pathlib import Path
import re,sys
p=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\Crash Team Racing.log')
groups=[]
current=[]
for line in p.open(encoding='utf-8',errors='replace'):
 if '[LEVEL BUCKET PROFILE] 1200 frames' in line:
  if current: groups.append(current)
  current=[]
 elif '[LEVEL BUCKET PROFILE] bucket=' in line:
  m=re.search(r'bucket=(\d+) kind=(\d+) role=(\d+) totalMs=([\d.]+) calls=(\d+)',line)
  if m:current.append(tuple(map(float,m.groups())))
if len(current)==11:groups.append(current)
print('PROFILE_GROUPS',len(groups))
if groups:
 useful=groups[-min(16,len(groups)):]
 for b in range(11):
  vals=[g[b] for g in useful if len(g)==11]
  if not vals:continue
  print('BUCKET',b,'kind',int(vals[0][1]),'role',int(vals[0][2]),'AVG_MS_PER_FRAME',round(sum(x[3] for x in vals)/(1200*len(vals)),4),'AVG_CALLS_PER_FRAME',round(sum(x[4] for x in vals)/(1200*len(vals)),2))
