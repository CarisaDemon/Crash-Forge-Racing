"""QA-only preproject unique wheel vertices 3-at-a-time with GTE RTPT, no OT reorder."""
from pathlib import Path
import hashlib,shutil
src=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source\game\DrawTires.c')
raw=src.read_bytes()
base='1634c9b1a2f934a304adb717b515560abf84a9887aab5bea2de97ab7a82bb1b5'
assert hashlib.sha256(raw).hexdigest()==base, 'Concurrent modification of DrawTires.c; abort'
assert b'DrawTires3D_BulkSlot' not in raw
newline=b'\r\n' if b'\r\n' in raw else b'\n'
def e(s):return s.encode('ascii').replace(b'\n',newline)
beforeAnchor=e('static int DrawTires3D_RenderOverride(')
assert raw.count(beforeAnchor)==1
helper=e(r'''/* Experimental batch GTE queue. The authored wheel triangle order,
 * GT3 textures, OT links and XY encoding remain unchanged. Only the vertex
 * projection sequence is grouped by unique wheel-local source index.
 * Marker is honored ONLY during stress; this proof-of-concept cache lives
 * until process exit, never shipped without proper mesh lifecycle cleanup. */
struct DrawTires3D_BulkPosition
{
    int positionIndex;
    const struct NativeObjVertex *source;
};
struct DrawTires3D_BulkWheel
{
    struct DrawTires3D_BulkPosition *positions;
    struct NativeObjProjectedVertex *projected;
    int count;
};
struct DrawTires3D_BulkSlot
{
    const struct NativeObjMesh *mesh;
    const struct NativeObjTriangle *triangles;
    int triangleCount, positionCount;
    struct DrawTires3D_BulkWheel wheels[4];
};
#define TIRE_BULK_SLOT_MAX 20
static struct DrawTires3D_BulkSlot sDrawTires3DBulkSlots[TIRE_BULK_SLOT_MAX];
static int sDrawTires3DBulkUsed;
static int DrawTires3D_BulkEnabled(void)
{
    static int checked,enabled;
    if(!checked)
    {
        FILE *f=fopen("debug/tires_bulk_rtpt_qa.enable","rb");
        enabled=(f!=NULL);
        if(f)fclose(f);
        checked=1;
        if(enabled)Platform_Log("[TIRE BULK QA] GTE RTPT batch requested\\n");
    }
    return enabled && NativePerf_IsStressTestMeasuring();
}
static void DrawTires3D_BulkClear(struct DrawTires3D_BulkSlot *slot)
{
    for(int w=0;w<4;++w)
    {
        free(slot->wheels[w].positions);
        free(slot->wheels[w].projected);
    }
    memset(slot,0,sizeof(*slot));
}
static struct DrawTires3D_BulkSlot *DrawTires3D_BulkGet(
    const struct NativeObjMesh *mesh)
{
    if(!mesh || mesh->positionCount<=0 || mesh->triangleCount<=0)
        return NULL;
    for(int i=0;i<sDrawTires3DBulkUsed;++i)
    {
        struct DrawTires3D_BulkSlot *slot=&sDrawTires3DBulkSlots[i];
        if(slot->mesh!=mesh)continue;
        if(slot->triangles==mesh->triangles &&
           slot->triangleCount==mesh->triangleCount &&
           slot->positionCount==mesh->positionCount)
            return slot;
        DrawTires3D_BulkClear(slot);
        break;
    }
    if(sDrawTires3DBulkUsed>=TIRE_BULK_SLOT_MAX)return NULL;
    struct DrawTires3D_BulkSlot *slot =
        &sDrawTires3DBulkSlots[sDrawTires3DBulkUsed];
    slot->mesh=mesh;
    slot->triangles=mesh->triangles;
    slot->positionCount=mesh->positionCount;
    slot->triangleCount=mesh->triangleCount;
    int *seen=calloc((size_t)mesh->positionCount,sizeof(*seen));
    if(!seen)goto failed;
    for(int w=0;w<4;++w)
    {
        struct DrawTires3D_BulkWheel *wheel=&slot->wheels[w];
        if(!(mesh->wheelMask&(1u<<w)))continue;
        wheel->positions=malloc((size_t)mesh->triangleCount*3u *
                                sizeof(*wheel->positions));
        wheel->projected=calloc((size_t)mesh->positionCount,
                                sizeof(*wheel->projected));
        if(!wheel->positions || !wheel->projected)goto failed;
        memset(seen,0,(size_t)mesh->positionCount*sizeof(*seen));
        for(int i=0;i<mesh->triangleCount;++i)
        {
            const struct NativeObjTriangle *t=&mesh->triangles[i];
            if(t->wheel!=w || !t->renderTextured || t->renderTexture==0)
                continue;
            for(int v=0;v<3;++v)
            {
                const int idx=t->v[v].projectionIndex;
                if(idx<0 || idx>=mesh->positionCount)goto failed;
                if(seen[idx])continue;
                seen[idx]=1;
                wheel->positions[wheel->count].positionIndex=idx;
                wheel->positions[wheel->count].source=&t->v[v];
                ++wheel->count;
            }
        }
    }
    free(seen);
    ++sDrawTires3DBulkUsed;
    Platform_Log("[TIRE BULK QA] mesh triangles=%d vertices=%d bulk positions=%d/%d/%d/%d\\n",
         mesh->triangleCount,mesh->positionCount,
         slot->wheels[0].count,slot->wheels[1].count,
         slot->wheels[2].count,slot->wheels[3].count);
    return slot;
failed:
    free(seen);
    DrawTires3D_BulkClear(slot);
    return NULL;
}
static int DrawTires3D_BulkProject(
    const struct NativeObjMesh *mesh,struct DrawTires3D_BulkSlot *slot,
    const struct DrawTiresScratch *scratch,const struct Instance *inst,
    const float spinSin[4],const float spinCos[4],float steerSin,float steerCos,
    const float shapeScale[4])
{
    static unsigned compareSamples,mismatchCount,caseCount;
    for(int w=0;w<4;++w)
    {
        struct DrawTires3D_BulkWheel *wheel=&slot->wheels[w];
        if(shapeScale[w]<=0.0f || wheel->count==0)continue;
        for(int k=0;k<wheel->count;k+=3)
        {
            const int n=((wheel->count-k)>=3)?3:(wheel->count-k);
            s16 xyz[3][3];
            for(int v=0;v<n;++v)
            {
                if(!DrawTires3D_ProjectVertex(mesh,scratch,inst,w,
                    wheel->positions[k+v].source,
                    spinSin[w],spinCos[w],steerSin,steerCos,shapeScale[w],
                    &xyz[v][0],&xyz[v][1],&xyz[v][2]))
                    return 0;
                if(n==3)
                {
                    MTC2(CTR_PackS16Pair(xyz[v][0],xyz[v][1]),v*2);
                    MTC2((u16)xyz[v][2],v*2+1);
                }
            }
            if(n==3)gte_rtpt_b();
            for(int v=0;v<n;++v)
            {
                const int posIdx=wheel->positions[k+v].positionIndex;
                struct NativeObjProjectedVertex *p=&wheel->projected[posIdx];
                const int fifo=(n==3)?v:2;
                if(n!=3)
                {
                    MTC2(CTR_PackS16Pair(xyz[v][0],xyz[v][1]),0);
                    MTC2((u16)xyz[v][2],1);
                    gte_rtps_b();
                }
                p->sxy=MFC2(12+fifo);
                p->depth=(u16)MFC2(17+fifo);
                if(!NativeGTE_GetCurrentSubpixelFixed(
                    fifo,&p->x16,&p->y16))
                {
                    p->x16=(s32)(s16)p->sxy*65536;
                    p->y16=(s32)(s16)(p->sxy>>16)*65536;
                }
                DrawTires3D_EncodeProjectionAxis(
                    p->x16,&p->packetX,&p->packetXFrac);
                DrawTires3D_EncodeProjectionAxis(
                    p->y16,&p->packetY,&p->packetYFrac);
                /* Sample single RTPS after RTPT for bit-exact parity; this
                 * affects only future GTE FIFO, never emitted tri packets. */
                if(n==3 && v==2 && (++compareSamples&31u)==0u)
                {
                    MTC2(CTR_PackS16Pair(xyz[v][0],xyz[v][1]),0);
                    MTC2((u16)xyz[v][2],1);
                    gte_rtps_b();
                    const u32 sx=MFC2(14);
                    const u16 dz=(u16)MFC2(19);
                    s32 fx=0,fy=0;
                    const int got=NativeGTE_GetCurrentSubpixelFixed(2,&fx,&fy);
                    if(sx!=p->sxy || dz!=p->depth ||
                       (got && (fx!=p->x16 || fy!=p->y16)))
                        ++mismatchCount;
                    if(++caseCount>=1024u)
                    {
                        Platform_Log("[TIRE BULK QA] RTPT_vs_RTPS compared=%u mismatches=%u\\n",
                            caseCount,mismatchCount);
                        caseCount=mismatchCount=0;
                    }
                }
            }
        }
    }
    return 1;
}

''')
patched=raw.replace(beforeAnchor,helper+beforeAnchor,1)
start=patched.index(beforeAnchor)
end=patched.find(e('static int DrawTiresSolid_StagePlayer('),start)
assert end>start
region=patched[start:end]
# Insert setup before projection cache generation; no run-time allocations when disabled
old=e('''\t/* Reuse the mesh projection cache for wheel vertices too. Each wheel''')
new=e('''\t/* Bulk GTE RTPT projection, strictly optional stress experiment. */
\tstruct DrawTires3D_BulkSlot *bulk=NULL;
\tif(DrawTires3D_BulkEnabled())
\t{
\t\tbulk=DrawTires3D_BulkGet(mesh);
\t\tif(bulk!=NULL && !DrawTires3D_BulkProject(
\t\t\tmesh,bulk,scratch,inst,spinSin,spinCos,steerSin,steerCos,shapeScale))
\t\t\tbulk=NULL;
\t}
\t/* Reuse the mesh projection cache for wheel vertices too. Each wheel''')
assert region.count(old)==1
region=region.replace(old,new,1)
# Insert early projection cache fast path, leaving original path byte-exact when disabled
old=e('''\t\tif (usedProjectionCache)
\t\t{
\t\t\tconst unsigned int expectedGeneration =''')
new=e('''\t\tif(bulk!=NULL)
\t\t{
\t\t\tusedProjectionCache=1;
\t\t\tfor(int v=0;v<3;++v)
\t\t\t{
\t\t\t\tconst int index=tri->v[v].projectionIndex;
\t\t\t\tstruct NativeObjProjectedVertex *p =
\t\t\t\t\t&bulk->wheels[wheelIndex].projected[index];
\t\t\t\tprojectedCacheEntry[v]=p;
\t\t\t\tprojectedSxy[v]=p->sxy;
\t\t\t\tprojectedDepth[v]=p->depth;
\t\t\t\tprojectedX16[v]=p->x16;
\t\t\t\tprojectedY16[v]=p->y16;
\t\t\t}
\t\t}
\t\telse if (usedProjectionCache)
\t\t{
\t\t\tconst unsigned int expectedGeneration =''')
assert region.count(old)==1
region=region.replace(old,new,1)
patched=patched[:start]+region+patched[end:]
repo=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
backupdir=repo/'backups'/'tire_bulk_rtpt_20261010'
backupdir.mkdir(parents=True,exist_ok=True)
bak=backupdir/'DrawTires.c.before'
assert not bak.exists(),'backup exists'
shutil.copy2(src,bak)
assert bak.read_bytes()==raw
src.write_bytes(patched)
print('BULK_TIRE_RTPT_QA_PATCHED',base,hashlib.sha256(patched).hexdigest(),'BACKUP',bak,flush=True)
