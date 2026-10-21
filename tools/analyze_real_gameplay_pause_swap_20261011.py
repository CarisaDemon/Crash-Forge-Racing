"""Separate real active racing frames from pause/menu frames in CTR telemetry.
Read-only streaming; never launches game or modifies settings.
"""
import csv, sys, math, collections, statistics
from pathlib import Path
src=Path(sys.argv[1]) if len(sys.argv)>1 else Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf\2026-10-10_23-56-20_v2.0.8\frame_times.csv")
names=['work_ms','swap_window_ms','gpu_frame_ms_latest','mainframe_level_geometry_ms',
       'level_draw_ovr_ms','level_sky_ms','render_submit_ms','mainframe_execute_instances_ms',
       'game_logic_ms','draw_calls','triangles','frame_index','frameCounter','timer']
class Stat:
    __slots__=('n','a','slow','swap5','swap8','swap16','total','last','runs')
    def __init__(self):
        self.n=0;self.a={k:[] for k in names[:11]};self.slow=collections.Counter()
        self.swap5=self.swap8=self.swap16=self.total=0
        self.last=None;self.runs=0
    def add(self,v,dominant):
        self.n+=1
        for i,k in enumerate(names[:11]):self.a[k].append(v[i])
        work=v[0];swap=v[1];self.total+=work
        if work>5:self.slow['>5ms']+=1;self.slow[dominant]+=1
        if work>10:self.slow['>10ms']+=1
        if swap>5:self.swap5+=1
        if swap>8:self.swap8+=1
        if swap>16:self.swap16+=1
def percent(a,p):
    if not a:return 0.0
    a=sorted(a)
    k=(len(a)-1)*p
    i=int(k)
    return a[i]*(1-(k-i))+a[min(i+1,len(a)-1)]*(k-i)
def describe(s,key):
    a=s.a[key]
    if not a:return 'none'
    avg=sum(a)/len(a)
    return ('%.3f/%.3f/%.3f/%.3f'%(avg,percent(a,.5),percent(a,.95),percent(a,.99)))
stats=collections.defaultdict(Stat)
combo=collections.Counter()
segments=[]
last_key=None;seg_frames=0;seg_work=0;seg_swaps=0;seg_start=0;seg_last=0
with src.open(newline='',encoding='utf-8-sig') as f:
    reader=csv.reader(f)
    header=next(reader)
    ix={n:header.index(n) for n in set(names)|{'level_id','game_mode1','loading_stage','bool_demo_mode','num_plyr','dominant_bucket'}}
    for fields in reader:
        try:
            lev=int(fields[ix['level_id']]);mode=int(fields[ix['game_mode1']]);loading=int(fields[ix['loading_stage']])
            demo=int(fields[ix['bool_demo_mode']]);np=int(fields[ix['num_plyr']])
            paused=(mode & 15)!=0
            if loading not in (-1,0):
                label='loading'
            elif lev in (39,41) or (mode & 0x2000) and lev not in (3,7):
                label='main-menu'
            elif paused:
                label='paused'
            elif demo:
                label='demo'
            elif lev in (3,7) or (np>=1 and lev<39):
                label='playing'
            else:
                label='other'
            v=[float(fields[ix[k]]) for k in names]
        except (ValueError, IndexError):
            continue
        key=(label,lev)
        combo[(label,lev,mode)]+=1
        stats[key].add(v, fields[ix['dominant_bucket']])
        stats[(label,'ALL')].add(v, fields[ix['dominant_bucket']])
        if last_key!=key:
            if last_key is not None:
                segments.append((last_key,seg_frames,seg_work,seg_swaps,seg_start,seg_last))
            last_key=key;seg_frames=0;seg_work=seg_swaps=0;seg_start=int(v[11])
        seg_frames+=1;seg_work+=v[0];seg_swaps+=int(v[1]>8);seg_last=int(v[11])
    if last_key is not None:segments.append((last_key,seg_frames,seg_work,seg_swaps,seg_start,seg_last))
print('CSV',src,'segments',len(segments))
print('COMBINATIONS:')
for (label,lev,mode),n in combo.most_common(26):
    print(' ',label,'level',lev,'mode',hex(mode),'frames',n)
print('\nCATEGORY:')
for key,s in sorted(stats.items(),key=lambda x:-x[1].n):
    if key[1]!='ALL' and s.n<200:continue
    print('\n',key,'frames',s.n,'work_total_s',round(s.total/1000,1),
          'approx_fps_for_mean_work',round(s.n/(s.total/1000),1),
          'slow_work_5ms',s.slow['>5ms'],'slow_work_10ms',s.slow['>10ms'],
          'swap_gt5',s.swap5,'swap_gt8',s.swap8,'swap_gt16',s.swap16)
    for col in names[:11]:
        print('  %-32s avg/p50/p95/p99 = %s'%(col,describe(s,col)))
    print('  slow_dominants:',s.slow.most_common(12))
print('\nLONG SEGMENTS (>=500 frames or >=1s of total work):')
for key,n,ms,stalls,beg,end in segments:
    if n>=500 or ms>=1000:print(key,'frames',n,'meanwork_ms',round(ms/max(1,n),3),
               'fps_work',round(1000*n/max(.0001,ms),1),'swap8',stalls,'rows',beg,end)
