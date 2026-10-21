"""Wire opt-in real OBJ mesh static GPU VBO residency, preserving retail output."""
from pathlib import Path
import hashlib,shutil
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
files={
 'main.c':'e2252b7398066dbfbcf43433c7d2f8fe476fb33b022c0c9a4314b8ff360faf23',
 'platform/native_gpu.c':'7866558ed5eef138d98e1fb7be4e4b0c2b937ad392310153127e065864b3b1e9',
 'game/DrawTires.c':'1634c9b1a2f934a304adb717b515560abf84a9887aab5bea2de97ab7a82bb1b5',
 'game/RenderBucket/RenderBucket_QueueExecute.c':'492657898f2d528f6951698fb95b339f0ba8138a1ebeead8cc3a129262fa2cd0'
}
raw={}
for n,sha in files.items():
 b=(root/n).read_bytes()
 assert hashlib.sha256(b).hexdigest()==sha,'Concurrent code change, abort '+n
 raw[n]=b
assert (root/'include/platform/native_gpu_model_qa.h').exists()
assert (root/'platform/native_gpu_model_qa.c').exists()
def replace(name,old,new):
 b=raw[name]
 eol=b'\r\n' if b'\r\n' in b else b'\n'
 a=old.encode('ascii').replace(b'\n',eol)
 c=new.encode('ascii').replace(b'\n',eol)
 assert b.count(a)==1,'Invalid unique anchor '+name+':'+old[:65]
 raw[name]=b.replace(a,c,1)
replace('main.c',
 '#include "platform/native_obj.c"',
 '#include "platform/native_obj.c"\n#include "platform/native_gpu_model_qa.c"')
replace('platform/native_gpu.c',
 '#include "platform/native_renderer.h"',
 '#include "platform/native_renderer.h"\n#include <platform/native_gpu_model_qa.h>')
replace('platform/native_gpu.c',
 '''\tClearSplits();
\tNativePerf_EndScope(NATIVE_PERF_BUCKET_DRAW_ALL_SPLITS);''',
 '''\t/* QA-only resident GPU buffers for OBJ assets staged by draw workers.
\t * Actual draw and OT translation remain retail and bit-identical. */
\tNativeGpuModel_FlushStaged();
\tClearSplits();
\tNativePerf_EndScope(NATIVE_PERF_BUCKET_DRAW_ALL_SPLITS);''')
replace('game/DrawTires.c',
 '#include <platform/native_obj.h>',
 '#include <platform/native_obj.h>\n#include <platform/native_gpu_model_qa.h>')
replace('game/DrawTires.c',
 '''\tif ((mesh == NULL) || (mesh->triangleCount <= 0))
\t\treturn 0;

\t/* One wheel-state lookup''',
 '''\tif ((mesh == NULL) || (mesh->triangleCount <= 0))
\t\treturn 0;
\tNativeGpuModel_StageMesh(mesh);

\t/* One wheel-state lookup''')
replace('game/RenderBucket/RenderBucket_QueueExecute.c',
 '#include <platform/native_obj.h>',
 '#include <platform/native_obj.h>\n#include <platform/native_gpu_model_qa.h>')
replace('game/RenderBucket/RenderBucket_QueueExecute.c',
 '''static void RenderBucket_DrawObj(struct RenderBucketDrawContext *ctx, const struct NativeObjMesh *mesh)
{
#if defined(CTR_NATIVE)
    const unsigned int kartColorTexture =''',
 '''static void RenderBucket_DrawObj(struct RenderBucketDrawContext *ctx, const struct NativeObjMesh *mesh)
{
#if defined(CTR_NATIVE)
    NativeGpuModel_StageMesh(mesh);
    const unsigned int kartColorTexture =''')
backup=root/'backups'/'gpu_models_resident_20261010'
assert not backup.exists(),'Backup already exists, abort'
backup.mkdir(parents=True)
for name,sha in files.items():
 p=backup/name.replace('/','_')
 shutil.copy2(root/name,p)
 assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
for name in files:
 path=root/name
 b=raw[name]
 path.write_bytes(b)
 print('GPU_MODEL_QA_WIRED',name,'new_sha',hashlib.sha256(b).hexdigest(),flush=True)
print('GPU_MODEL_QA_BACKUP',backup,flush=True)
