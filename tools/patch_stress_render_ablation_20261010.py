"""Diagnostic-only removal of large rendering stages during silent stress tests.
Never disables retail rendering without opt-in and NativePerf_IsStressTestMeasuring.
Masks: 1 tires, 2 instance draw, 4 track geometry; no main executable touched.
DO NOT SHIP: ablated visuals are deliberately invalid.
"""
from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
src=root/'game/MAIN/MainFrame_RenderFrame.c'
before=src.read_bytes()
assert hashlib.sha256(before).hexdigest()=='2c86d7b1e31e45b123b7c13581a25bc918b4c8bfb0bc4308e4616ada55a4b0cf'
bk=root/'backups/stress_render_ablation_20261010'
bk.mkdir(parents=True,exist_ok=True)
prior=bk/'MainFrame_RenderFrame.c.before'
if prior.exists(): assert prior.read_bytes()==before
else: prior.write_bytes(before)
eol='\r\n' if b'\r\n' in before else '\n'
s=before.decode('utf-8')
def repl(old,new):
 global s
 assert s.count(old)==1,(old[:75],s.count(old))
 s=s.replace(old,new,1)
repl('volatile int gCtrDebugSkipLevelGeometry = 0;',
'''volatile int gCtrDebugSkipLevelGeometry = 0;
#if defined(CTR_NATIVE)
/* Diagnostic render ablation, stress-only. Proves where FPS ceilings lie.
 * 1=no 3D tire draw, 2=no OBJ/renderbucket instance draw,
 * 4=no terrain geometry. Game pixels deliberately differ; NEVER release. */
static int MainFrame_StressAblationMask(void)
{
    static int checked,mode;
    if(!checked)
    {
        FILE *f=fopen("debug/stress_ablation_mask.txt","rb");
        if(f)
        {
            if(fscanf(f,"%d",&mode)!=1)mode=0;
            fclose(f);
        }
        checked=1;
        mode &= 7;
    }
    return NativePerf_IsStressTestMeasuring() ? mode : 0;
}
#define MAINFRAME_STRESS_ABLATION_MASK() MainFrame_StressAblationMask()
#else
#define MAINFRAME_STRESS_ABLATION_MASK() 0
#endif''')
repl('RenderBucket_ExecuteAllInstances(gGT);',
'''if ((MAINFRAME_STRESS_ABLATION_MASK() & 2)==0)
        RenderBucket_ExecuteAllInstances(gGT);''')
repl('RenderAllTires(gGT);',
'''if ((MAINFRAME_STRESS_ABLATION_MASK() & 1)==0)
        RenderAllTires(gGT);''')
repl('if (gCtrDebugSkipLevelGeometry == 0)',
'''if (gCtrDebugSkipLevelGeometry == 0 &&
            (MAINFRAME_STRESS_ABLATION_MASK() & 4)==0)''')
# Note: CRLF preserved to keep source reasonable on Windows.
src.write_bytes(s.replace('\n',eol).encode('utf-8') if eol=='\r\n' and '\r\n' not in s else s.encode('utf-8'))
print('STRESS_ONLY_ABLATION_PATCHED',hashlib.sha256(src.read_bytes()).hexdigest(),'BACKUP',prior,flush=True)
