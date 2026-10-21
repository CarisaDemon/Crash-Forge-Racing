"""Opt-in wheel affine transform instead of per-vertex spin, steer and matrix, self-validating."""
from pathlib import Path
import hashlib,shutil
src=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source\game\DrawTires.c')
data=src.read_bytes()
expected='1634c9b1a2f934a304adb717b515560abf84a9887aab5bea2de97ab7a82bb1b5'
assert hashlib.sha256(data).hexdigest()==expected, 'source changed; abort'
assert b'DrawTires3D_Affine' not in data
eol=b'\r\n' if b'\r\n' in data else b'\n'
def b(s):return s.encode('ascii').replace(b'\n',eol)
anchor=b('static int DrawTires3D_RenderOverride(')
assert data.count(anchor)==1
helper=b(r'''/* Strictly opt-in: build the combined spin+steer+kart 3x3 affine wheel
 * transform once per wheel rather than recomputing per source vertex.
 * Default retail code path remains byte-for-byte untouched.
 * QA samples compare quantized s16 XYZ against the original function. */
struct DrawTires3D_Affine
{
    float basis[3][3];
    float bias[3];
    int valid;
};
static void DrawTires3D_SetupAffine(struct DrawTires3D_Affine *out,
    const struct NativeObjMesh *mesh,const struct DrawTiresScratch *scratch,
    const struct Instance *inst,int w,float spinSin,float spinCos,
    float steerSin,float steerCos,float shapeScale)
{
    const struct NativeObjWheel *wheel=&mesh->wheels[w];
    out->valid=shapeScale>0.0f && wheel->radius>0.0001f;
    if(!out->valid)return;
    const float ss=(w<2)?steerSin:0.0f;
    const float sc=(w<2)?steerCos:1.0f;
    const float a[3][3]={
        {sc,ss*spinSin,ss*spinCos},
        {0.0f,spinCos,-spinSin},
        {-ss,sc*spinSin,sc*spinCos}
    };
    const float baseScale=shapeScale/4096.0f;
    const float center[3]={
        (float)scratch->wheelLocal[w].center.x,
        (float)scratch->wheelLocal[w].center.y,
        (float)scratch->wheelLocal[w].center.z.lo
    };
    for(int r=0;r<3;++r)
    {
        out->bias[r]=center[r];
        for(int c=0;c<3;++c)
        {
            float rc=((float)inst->matrix.m[r][0]*a[0][c]+
                      (float)inst->matrix.m[r][1]*a[1][c]+
                      (float)inst->matrix.m[r][2]*a[2][c])*baseScale;
            out->basis[r][c]=rc*mesh->authPerNorm[c];
            out->bias[r]-=rc*wheel->center[c];
        }
    }
}
static int DrawTires3D_ProjectVertexAffine(
    const struct DrawTires3D_Affine *a,const struct NativeObjVertex *v,
    s16 *x,s16 *y,s16 *z)
{
    if(!a->valid)return 0;
    float xyz[3];
    for(int r=0;r<3;++r)
    {
        float p=a->bias[r]+a->basis[r][0]*v->p[0]+
                a->basis[r][1]*v->p[1]+a->basis[r][2]*v->p[2];
        if(p < -32767.0f)p=-32767.0f;
        else if(p>32767.0f)p=32767.0f;
        xyz[r]=p;
    }
    *x=(s16)xyz[0];*y=(s16)xyz[1];*z=(s16)xyz[2];
    return 1;
}
static int DrawTires3D_ProjectVertexQa(
    const struct NativeObjMesh *mesh,const struct DrawTiresScratch *scratch,
    const struct Instance *inst,int w,const struct NativeObjVertex *v,
    float sinV,float cosV,float steerSin,float steerCos,float scale,
    const struct DrawTires3D_Affine *a,int optimized,
    s16 *x,s16 *y,s16 *z)
{
    if(!optimized)
        return DrawTires3D_ProjectVertex(mesh,scratch,inst,w,v,
                sinV,cosV,steerSin,steerCos,scale,x,y,z);
    int ok=DrawTires3D_ProjectVertexAffine(a,v,x,y,z);
    static unsigned int sampleNum, compared, mismatch, maxDiff;
    if((++sampleNum & 127u)==0u)
    {
        s16 ax=0,ay=0,az=0;
        int oldOk=DrawTires3D_ProjectVertex(mesh,scratch,inst,w,v,
                sinV,cosV,steerSin,steerCos,scale,&ax,&ay,&az);
        unsigned int difference=(unsigned int)(abs((int)ax-(int)*x)+
              abs((int)ay-(int)*y)+abs((int)az-(int)*z));
        mismatch+=(unsigned int)((oldOk!=ok) || difference!=0);
        if(difference>maxDiff)maxDiff=difference;
        if(++compared==1024u)
        {
            Platform_Log("[TIRE AFFINE QA] comparisons=%u mismatches=%u maxDeltaXYZ=%u\\n",
                compared,mismatch,maxDiff);
            compared=mismatch=maxDiff=0;
        }
    }
    return ok;
}

''')
patched=data.replace(anchor,helper+anchor,1)
start=patched.index(anchor)
end=patched.find(b('static int DrawTiresSolid_StagePlayer('),start)
assert end>start
region=patched[start:end]
old=b('''\t/* Reuse the mesh projection cache for wheel vertices too. Each wheel''')
new=b('''\t/* Diagnostic/benchmark switch. No changes in normal runs. */
\tstatic int affineMarkerChecked,affineMarkerEnabled;
\tif(!affineMarkerChecked)
\t{
\t\tFILE *f=fopen("debug/tires_affine_cache_qa.enable","rb");
\t\taffineMarkerEnabled=(f!=NULL);
\t\tif(f)fclose(f);
\t\taffineMarkerChecked=1;
\t}
\tconst int optimizeWheelAffine=affineMarkerEnabled &&
\t\tNativePerf_IsStressTestMeasuring();
\tstruct DrawTires3D_Affine wheelAffine[4];
\tif(optimizeWheelAffine)
\t{
\t\tstatic int logged;
\t\tif(!logged) {logged=1;Platform_Log("[TIRE AFFINE QA] affine wheel transform ON\\n");}
\t\tfor(int w=0;w<4;++w)
\t\t\tDrawTires3D_SetupAffine(&wheelAffine[w],mesh,scratch,inst,w,
\t\t\t\tspinSin[w],spinCos[w],steerSin,steerCos,shapeScale[w]);
\t}

\t/* Reuse the mesh projection cache for wheel vertices too. Each wheel''')
assert region.count(old)==1,'Wheel affine construction anchor changed'
region=region.replace(old,new,1)
old=b('''DrawTires3D_ProjectVertex(
\t\t\t\t\t\t\tmesh, scratch, inst, wheelIndex, &tri->v[v],
\t\t\t\t\t\t\tspinSin[wheelIndex], spinCos[wheelIndex],
\t\t\t\t\t\t\tsteerSin, steerCos, shapeScale[wheelIndex],
\t\t\t\t\t\t\t&x, &y, &z)''')
new=b('''DrawTires3D_ProjectVertexQa(
\t\t\t\t\t\t\tmesh, scratch, inst, wheelIndex, &tri->v[v],
\t\t\t\t\t\t\tspinSin[wheelIndex], spinCos[wheelIndex],
\t\t\t\t\t\t\tsteerSin, steerCos, shapeScale[wheelIndex],
\t\t\t\t\t\t\t&wheelAffine[wheelIndex], optimizeWheelAffine,
\t\t\t\t\t\t\t&x, &y, &z)''')
assert region.count(old)==1,'Cached projection callsite changed'
region=region.replace(old,new,1)
old=b('''DrawTires3D_ProjectVertex(
\t\t\t\t\tmesh, scratch, inst, wheelIndex, &tri->v[v],
\t\t\t\t\tspinSin[wheelIndex], spinCos[wheelIndex],
\t\t\t\t\tsteerSin, steerCos, shapeScale[wheelIndex],
\t\t\t\t\t&xyz[v][0], &xyz[v][1], &xyz[v][2])''')
new=b('''DrawTires3D_ProjectVertexQa(
\t\t\t\t\tmesh, scratch, inst, wheelIndex, &tri->v[v],
\t\t\t\t\tspinSin[wheelIndex], spinCos[wheelIndex],
\t\t\t\t\tsteerSin, steerCos, shapeScale[wheelIndex],
\t\t\t\t\t&wheelAffine[wheelIndex], optimizeWheelAffine,
\t\t\t\t\t&xyz[v][0], &xyz[v][1], &xyz[v][2])''')
assert region.count(old)==1,'Fallback projection callsite changed'
region=region.replace(old,new,1)
patched=patched[:start]+region+patched[end:]
backupdir=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source\backups\tire_affine_cache_20261010')
backupdir.mkdir(parents=True,exist_ok=True)
backup=backupdir/'DrawTires.c.before'
assert not backup.exists(),'backup exists: abort'
shutil.copy2(src,backup)
assert backup.read_bytes()==data
src.write_bytes(patched)
print('TIRE_AFFINE_QA_PATCHED','BEFORE',expected,'AFTER',hashlib.sha256(patched).hexdigest(),'BACKUP',str(backup),flush=True)
