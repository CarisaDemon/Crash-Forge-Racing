from pathlib import Path
import re,shutil,hashlib
s=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
paths=[s/'platform/native_level_pc.c',s/'include/platform/native_renderer.h',s/'game/226/226_00_DrawLevelOvr1P.c']
raw=[p.read_bytes() for p in paths]
assert all(b'NativeRenderer_LevelPCWorldDepthQA' not in b for b in raw)
bk=s/'backups'/'gpu_near_fallback_20261009'
bk.mkdir(parents=True,exist_ok=True)
for p in paths:
 backup=bk/(p.name+'.before')
 assert not backup.exists()
 shutil.copy2(p,backup)
def nl(data):return b'\r\n' if b'\r\n' in data else b'\n'
a,b,c=raw
n=nl(a)
api=b'''/* Camera-space Z of a precompiled native terrain vertex, QA only. */
float NativeRenderer_LevelPCWorldDepthQA(float x, float y, float z)
{
    const struct NativeLevelPCMesh *pc=&s_nativeLevelPC;
    if(!pc->valid || pc->viewportW<=0) return -1.0f;
    return pc->matrix[2]*x+pc->matrix[5]*y+pc->matrix[8]*z+pc->translation[2];
}

'''.replace(b'\n',n)
anchor=b'int NativeRenderer_LevelPCQueueBlock('
assert a.count(anchor)==1
a=a.replace(anchor,api+anchor,1)
h=b'float NativeRenderer_LevelPCWorldDepthQA(float x, float y, float z);'+nl(b)
assert b.count(anchor)==1
b=b.replace(anchor,h+anchor,1)
n=nl(c)
helper=b'''/* Conservative stress-only near-camera fallback for the resident GPU mesh.
 * The native quad has no PS1 near subdivision, so preserve retail rendering
 * whenever ANY of its original nine vertices is too close to the camera. */
static int DrawLevelOvr1P_NativeGpuNearFallback(
    const struct mesh_info *mesh,const struct QuadBlock *block)
{
    static int checked,threshold;
    if(!checked)
    {
        FILE *f=fopen("debug/level_pc_gpu_near_fallback_stress.txt","rb");
        if(f)
        {
            if(fscanf(f,"%d",&threshold)!=1 || threshold<1 || threshold>5000)
                threshold=0;
            fclose(f);
        }
        checked=1;
        if(threshold)
            Platform_Log("[LEVEL PC GPU] stress near-zone fallback minZ=%d\\n",threshold);
    }
    if(!threshold || !NativePerf_IsStressTestMeasuring())return 0;
    for(int j=0;j<9;++j)
    {
        const u32 vi=block->index[j];
        if(vi>=(u32)mesh->numVertex)return 1;
        const struct LevVertex *v=&mesh->ptrVertexArray[vi];
        const float z=NativeRenderer_LevelPCWorldDepthQA(
            (float)v->pos.x,(float)v->pos.y,(float)v->pos.z);
        if(!(z>=(float)threshold))return 1;
    }
    return 0;
}

'''.replace(b'\n',n)
anchor=b'static int DrawLevelOvr1P_NativeGpuBypassTryQueue('
assert c.count(anchor)==1
c=c.replace(anchor,helper+anchor,1)
pat=rb'([ \t]*)return NativeRenderer_LevelPCQueueBlock\(\r?\n([ \t]*)mesh->ptrQuadBlockArray,\(int\)\(block - mesh->ptrQuadBlockArray\)\);'
assert len(list(re.finditer(pat,c)))==1
def inject(m):
 return m.group(1)+b'if(DrawLevelOvr1P_NativeGpuNearFallback(mesh,block))return 0;'+n+m.group(0)
c=re.sub(pat,inject,c,count=1)
for p,data,old in zip(paths,(a,b,c),raw):
 assert data!=old
 p.write_bytes(data)
 print('PATCHED',p.name,'BEFORE',hashlib.sha256(old).hexdigest(),'AFTER',hashlib.sha256(data).hexdigest(),flush=True)
print('BACKUPS',bk,flush=True)
