from pathlib import Path
from shutil import copy2
import hashlib

root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
baseline=root/"backups/multithread_wheel_prep_20261011"
targets={
    "main":root/"main.c",
    "rb":root/"game/RenderBucket/RenderBucket_QueueExecute.c"
}
before={}
current={}
for k,path in targets.items():
    original=(baseline/path.name).read_bytes()
    raw=path.read_bytes()
    assert raw==original,(k,"changed since backup, refusing patch")
    before[k]=raw
    current[k]=raw.decode("utf-8")

def edit(k,a,b,label):
    raw=before[k]
    if b"\r\n" in raw:
        a=a.replace("\r\n","\n").replace("\n","\r\n")
        b=b.replace("\r\n","\n").replace("\n","\r\n")
    n=current[k].count(a)
    assert n==1,(label,k,n,a[:160])
    current[k]=current[k].replace(a,b,1)
    print("PATCH",k,label)

edit("main",'#include "platform/native_jobs.h"',
     '#include "platform/native_jobs.h"\n#include "platform/native_wheel_jobs.h"',"declare wheel worker header")
edit("main",'#include "platform/native_jobs.c"',
     '#include "platform/native_jobs.c"\n#include "platform/native_wheel_jobs.c"',"include worker C in unity")

# Only the real game shutdown path, not replay scheduler startup error.
edit("main",
     "\tNativeJobs_Shutdown();\n\tPlatform_Shutdown();\n\treturn NativeConsole_Return(result);",
     "\tNativeWheelJobs_Shutdown();\n\tNativeJobs_Shutdown();\n\tPlatform_Shutdown();\n\treturn NativeConsole_Return(result);",
     "release worker scratch after game exit")

edit("rb","#include <platform/native_gpu_model_qa.h>",
    "#include <platform/native_gpu_model_qa.h>\n#include <platform/native_wheel_jobs.h>",
    "worker types in renderer")

edit("rb",
    '''#endif

    /* Emit native texture bindings inside the ordering table so each triangle
     * retains the game's viewport, track occlusion and draw ordering. */
    for (int i = 0; i < mesh->triangleCount; ++i) {''',
    '''#endif

#if defined(CTR_NATIVE)
    /* Stress-only CPU multithreading: wheel rotation/steer math runs on the
     * existing SDL worker pool. Read-only meshes and a frame-local immutable
     * copy of transforms; wait for completion BEFORE writing any GTE regs,
     * primitive packets, or ordering-table links on the main thread.
     * A NULL prepass preserves the exact original single-thread path. */
    const struct NativeWheelPreparedTriangle *wheelPrepared = NULL;
    if (mesh->wheelMask != 0 && !isCustomTrack && !isBodyPatch)
        wheelPrepared = NativeWheelJobs_Prepare(
            mesh, angles, sine, cosine, steerAngle, steerSin, steerCos,
            drawOffsetScaled, attachedScale);
#endif

    /* Emit native texture bindings inside the ordering table so each triangle
     * retains the game's viewport, track occlusion and draw ordering. */
    for (int i = 0; i < mesh->triangleCount; ++i) {''',"parallel wheel positions pre-pass")

edit("rb",
    '''            else
            {
                const float *center = mesh->wheels[wheel].center;
                for (int j = 0; j < 3; ++j)
                {''',
    '''            else
            {
#if defined(CTR_NATIVE)
                if (wheelPrepared != NULL && wheel >= 0 && wheel < 4)
                {
                    /* Pure worker output; only the main thread touches GTE. */
                    for (int j = 0; j < 3; ++j)
                    {
                        MTC2(RenderBucket_PackXY(
                            wheelPrepared[i].pos[j][0],
                            wheelPrepared[i].pos[j][1]), j * 2);
                        MTC2(wheelPrepared[i].pos[j][2], j * 2 + 1);
                    }
                }
                else
#endif
                {
                const float *center = mesh->wheels[wheel].center;
                for (int j = 0; j < 3; ++j)
                {''',"use worker positions with unchanged OT/GTE")

edit("rb",
    '''                    MTC2((s16)z, j * 2 + 1);
                }
            }

            gte_rtpt();''',
    '''                    MTC2((s16)z, j * 2 + 1);
                }
                }
            }

            gte_rtpt();''',"close serial fallback after prepass branch")

for k,path in targets.items():
    assert path.read_bytes()==before[k],f"Source modified during patch: {path}"
for k,path in targets.items():
    path.write_bytes(current[k].encode("utf-8"))
    print("UPDATED",path,"SHA256",hashlib.sha256(path.read_bytes()).hexdigest()[:22])
print("WHEEL_PARALLEL_STRESS_SOURCE_PATCHED")
