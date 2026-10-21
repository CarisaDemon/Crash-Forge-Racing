from pathlib import Path
from collections import defaultdict
from time import perf_counter
import csv
base=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\perf')
runs=['2026-10-09_10-21-47_v2.0.8','2026-10-09_09-53-54_v2.0.8','2026-10-09_09-16-05_v2.0.8']
fields=['total_ms','mainframe_level_geometry_ms','level_draw_ovr_ms','mainframe_execute_instances_ms','mainframe_effects_ms','render_submit_ms','draw_otag_parse_ms','gpu_frame_ms_latest','draw_calls','triangles']
for run in runs:
    start=perf_counter()
    path=base/run/'frame_times.csv'
    if not path.exists():
        print('MISSING',run,flush=True);continue
    stats=defaultdict(lambda:[0.0]*(1+len(fields)))
    try:
        with path.open('r',newline='',encoding='utf-8',errors='replace',buffering=4*1024*1024) as f:
            header=f.readline().strip().split(',')
            idx={key:header.index(key) for key in (fields+['level_id','game_mode1','loading_stage','bool_demo_mode','num_plyr'])}
            for line in f:
                row=line.rstrip('\r\n').split(',')
                if len(row)!=len(header):continue
                key=tuple(row[idx[k]] for k in ['level_id','game_mode1','loading_stage','bool_demo_mode','num_plyr'])
                entry=stats[key];entry[0]+=1
                for i,k in enumerate(fields):entry[i+1]+=float(row[idx[k]])
        print('RUN',run,'SECONDS',round(perf_counter()-start,1),'GROUPS',len(stats),flush=True)
        for key,arr in sorted(stats.items(),key=lambda kv:-kv[1][0])[:19]:
            n=int(arr[0])
            if n<250:continue
            values=[round(v/n,4) for v in arr[1:]]
            print('SCENE',key,'FRAMES',n,'FPS',round(1000/values[0],1) if values[0] else 0,
                  'frame',values[0],'geo',values[1],'draw_ovr',values[2],'instances',values[3],
                  'effects',values[4],'submit',values[5],'ot_parse',values[6],'gpu',values[7],
                  'calls',values[8],'tris',values[9],flush=True)
    except Exception as e:
        print('ERROR',run,repr(e),flush=True)
print('ANALYSIS_COMPLETE')
