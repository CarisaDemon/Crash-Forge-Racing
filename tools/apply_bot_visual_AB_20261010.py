"""Temporary stress-only A/B: alternate visible/hidden BOT 3D models.
All 8 AI drivers continue physical simulation; no changes to normal races.
Visibility follows GameTracker simulation tick parity to make nearby camera
positions and background geometry comparable in one recording.
Requires debug/perf.bot_profile so NativePerf_BotIDForInstance can resolve
the entry to the correct driver. Must not run in public gameplay.
"""
from pathlib import Path
import hashlib
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
p=root/"game"/"RenderBucket"/"RenderBucket_QueueExecute.c"
raw=p.read_bytes()
nl="\r\n" if b"\r\n" in raw else "\n"
s=raw.decode("utf-8").replace("\r\n","\n")
a="""void RenderBucket_Execute(void *param_1, struct PrimMem *param_2)
{
"""
b="""#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
/* Diagnostic ONLY. Each game tick (not each high-Hz present) alternates
 * model visibility. PS1 physics, AI, collision, particles and camera remain
 * active: only that driver's model packet preparation is omitted.
 * Mode 1: alternating ticks, mode 2: all models hidden. Default unchanged. */
static int RenderBucket_NativeBotVisualAB(void)
{
    static int checked,mode;
    if(!checked)
    {
        FILE *f=fopen("debug/perf.bot_visual_ab","rb");
        checked=1;
        if(f)
        {
            if(fscanf(f,"%d",&mode)!=1 || mode<1 || mode>2)mode=0;
            fclose(f);
            if(mode)
                Platform_Log("[BOT MODEL AB] enabled mode=%d; only stress-test bot model packet generation can be suppressed\\\\n",mode);
        }
    }
    if(mode==0 || !NativePerf_IsStressTestMeasuring() ||
       !sdata || !sdata->gGT)return 0;
    return mode==2 || (sdata->gGT->frameCounter & 1u)==0;
}
#endif

void RenderBucket_Execute(void *param_1, struct PrimMem *param_2)
{
"""
if s.count(a)!=1:raise RuntimeError("RenderBucket_Execute anchor mismatch")
s=s.replace(a,b,1)
a="""        const int botModelID=NativePerf_BotIDForInstance(entry->inst);
        if(botModelID>=0)
            NativePerf_BotBegin(botModelID,NATIVE_PERF_BOT_RENDER);
"""
b="""        const int botModelID=NativePerf_BotIDForInstance(entry->inst);
        /* Paired visibility test, not a production option: this skips only
         * 3D model submission, never AI/physics/gameplay or other objects. */
        if(botModelID>=0 && RenderBucket_NativeBotVisualAB())
            continue;
        if(botModelID>=0)
            NativePerf_BotBegin(botModelID,NATIVE_PERF_BOT_RENDER);
"""
if s.count(a)!=1:raise RuntimeError("Per-bot draw anchor mismatch")
s=s.replace(a,b,1)
s=s.replace('can be suppressed\\\\n"','can be suppressed\\n"')
if p.read_bytes()!=raw:raise RuntimeError("Concurrent source edit detected")
folder=root/"backups"/"bot_model_ab_20261010"
folder.mkdir(parents=True,exist_ok=True)
bak=folder/(p.name+".before_"+hashlib.sha256(raw).hexdigest()[:12]+".bak")
if not bak.exists():bak.write_bytes(raw)
p.write_bytes(s.replace("\n",nl).encode("utf-8"))
print("BACKUP",bak)
print("PATCHED",p,"; all default gameplay behavior unchanged")
