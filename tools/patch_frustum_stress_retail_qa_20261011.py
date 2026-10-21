from pathlib import Path
from shutil import copy2
import hashlib
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
f=root/"game/RenderLevel/RenderLists.c"
b=root/"backups/frustum_stress_A_B_20261011/RenderLists.c"
assert f.is_file() and not b.exists(),(f,b)
a=f.read_bytes()
s=a.decode("utf-8")
crlf="\r\n" if b"\r\n" in a else "\n"
def patch(old,new,name):
 global s
 if crlf=="\r\n":
  old=old.replace("\n","\r\n")
  new=new.replace("\n","\r\n")
 assert s.count(old)==1,(name,s.count(old))
 s=s.replace(old,new,1)
 print("QA_EDIT",name)
patch("""#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
struct NativeStressFrustumCache""",
"""#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
/* A/B-only override: use original PS1 BSP/frustum during the same bot stress.
 * The existing native stress renderer stays unchanged without this marker. */
static int RenderLists_RetailFrustumStressQA(void)
{
    static int checked,enabled;
    if(!checked)
    {
        FILE *f=fopen("debug/level_retail_frustum_stress.enable","rb");
        enabled=f!=NULL;
        if(f)fclose(f);
        checked=1;
        if(enabled)
            Platform_Log("[RENDER LISTS QA] PS1 retail frustum forced in 8-bot stress\\n");
    }
    return enabled && NativePerf_IsStressTestMeasuring();
}
struct NativeStressFrustumCache""","stress-only switch")
patch("""static int RenderLists_BoxPassesFrustum(struct PushBuffer *pb, const struct BoundingBox *box)
{
\ts16 point[3];
\tconst struct PushBufferFrustumPlane *plane;

#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
\tif (NativePerf_IsStressTestMeasuring())
\t\treturn RenderLists_NativeBoxPassesCameraFrustum(pb, box);""",
"""static int RenderLists_BoxPassesFrustum(struct PushBuffer *pb, const struct BoundingBox *box)
{
\ts16 point[3];
\tconst struct PushBufferFrustumPlane *plane;

#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
\tif (NativePerf_IsStressTestMeasuring() && !RenderLists_RetailFrustumStressQA())
\t\treturn RenderLists_NativeBoxPassesCameraFrustum(pb, box);""","retail vs native leaf frustum")
patch("""child = &bspRoot[((u16)childID) & BSP_CHILD_ID_INDEX_MASK];
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
\tif (NativePerf_IsStressTestMeasuring())
\t{""",
"""child = &bspRoot[((u16)childID) & BSP_CHILD_ID_INDEX_MASK];
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
\tif (NativePerf_IsStressTestMeasuring() && !RenderLists_RetailFrustumStressQA())
\t{""","retail vs native BSP branch")
b.parent.mkdir(parents=True,exist_ok=True)
copy2(f,b)
assert f.read_bytes()==a,"Concurrent RenderLists.c edit detected"
f.write_bytes(s.encode("utf-8"))
print("BACKUP_SHA",hashlib.sha256(b.read_bytes()).hexdigest()[:24])
print("PATCH_SHA",hashlib.sha256(f.read_bytes()).hexdigest()[:24])
