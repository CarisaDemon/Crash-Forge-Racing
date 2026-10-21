"""Experimental per-frame sky vertex projection cache, strictly opt-in.
Reads source, validates exact anchors, creates source backup before writing.
Mode 1 is numerical parity QA; mode 2 uses only flag-free projected vertices.
"""
from pathlib import Path
import hashlib
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
f=root/"game"/"DrawSky.c"
raw=f.read_bytes()
nl="\r\n" if b"\r\n" in raw else "\n"
s=raw.decode("utf-8").replace("\r\n","\n")
original=s
def replace(old,new,label):
 global s
 n=s.count(old)
 if n!=1:raise RuntimeError("%s unexpected anchor count=%d"%(label,n))
 s=s.replace(old,new,1)

replace(
'''#include <common.h>

struct DrawSkyContext
''',
'''#include <common.h>

/* Strictly optional internal QA. Production and default sky PS1 packet
 * generation have no extra work or allocations. */
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
struct DrawSkyProjectedVertex
{
    u32 sxy;
    u8 valid;
};
static struct DrawSkyProjectedVertex *s_skyProjected;
static int s_skyProjectedCapacity;
static u64 s_skyCacheEligibleFaces;
static u64 s_skyCacheMismatchFaces;
static u64 s_skyCacheFastFaces;
static u64 s_skyCacheFallbackFaces;
static u64 s_skyCacheSeenFaces;
static u64 s_skyCacheSeenVertices;
static int s_skyCacheFrames;

static int DrawSky_CacheMode(void)
{
    static int checked,mode;
    if(!checked)
    {
        FILE *f=fopen("debug/sky_vertex_cache_qa.txt","rb");
        checked=1;
        if(f)
        {
            int requested=0;
            if(fscanf(f,"%d",&requested)==1 && (requested==1||requested==2))
                mode=requested;
            fclose(f);
            if(mode)
                Platform_Log("[SKY CACHE QA] optional PS1 sky vertex batch mode=%d\\n",mode);
        }
    }
    return NativePerf_IsStressTestMeasuring()?mode:0;
}

static int DrawSky_BuildProjected(const struct Skybox *sky)
{
    const int n=sky->numVertex;
    if(n<=0 || n>5461 || !sky->ptrVertex) return 0;
    if(s_skyProjectedCapacity<n)
    {
        struct DrawSkyProjectedVertex *p=(struct DrawSkyProjectedVertex *)
            realloc(s_skyProjected,(size_t)n*sizeof(*p));
        if(!p) return 0;
        s_skyProjected=p;
        s_skyProjectedCapacity=n;
    }
    /* The GTE RTPT command projects three input vertices independently.
     * Packing the unique sky positions in triples removes repeated RTPT
     * evaluations on faces sharing vertices. Flagged batches are never used
     * for accelerated rasterization: retail handles all exceptional cases. */
    for(int i=0;i<n;i+=3)
    {
        const struct ShortVertex *a=&sky->ptrVertex[i];
        const struct ShortVertex *b=&sky->ptrVertex[i+((i+1<n)?1:0)];
        const struct ShortVertex *c=&sky->ptrVertex[i+((i+2<n)?2:0)];
        MTC2(*(const u32 *)(const void *)&a->Position,0);
        MTC2(*((const u32 *)(const void *)&a->Position+1),1);
        MTC2(*(const u32 *)(const void *)&b->Position,2);
        MTC2(*((const u32 *)(const void *)&b->Position+1),3);
        MTC2(*(const u32 *)(const void *)&c->Position,4);
        MTC2(*((const u32 *)(const void *)&c->Position+1),5);
        gte_rtpt_b();
        const int good=CFC2(31)==0;
        s_skyProjected[i].sxy=MFC2(12);
        s_skyProjected[i].valid=(u8)good;
        if(i+1<n)
        {
            s_skyProjected[i+1].sxy=MFC2(13);
            s_skyProjected[i+1].valid=(u8)good;
        }
        if(i+2<n)
        {
            s_skyProjected[i+2].sxy=MFC2(14);
            s_skyProjected[i+2].valid=(u8)good;
        }
    }
    s_skyCacheSeenVertices+=(u64)n;
    return 1;
}

static int DrawSky_CachedIndices(
    const struct DrawSkyContext *ctx,const struct SkyboxFace *face,
    int *i0,int *i1,int *i2)
{
    const int stride=(int)sizeof(struct ShortVertex);
    if(!ctx->cacheReady || (face->A%stride)||(face->B%stride)||(face->C%stride))
        return 0;
    *i0=face->A/stride;
    *i1=face->B/stride;
    *i2=face->C/stride;
    if(*i0>=ctx->cacheVertices || *i1>=ctx->cacheVertices ||
       *i2>=ctx->cacheVertices)
        return 0;
    return s_skyProjected[*i0].valid &&
           s_skyProjected[*i1].valid &&
           s_skyProjected[*i2].valid;
}

static void DrawSky_LogCacheFrame(void)
{
    if(++s_skyCacheFrames%1200==0)
    {
        Platform_Log("[SKY CACHE QA] frames=1200 vertices=%llu faces=%llu eligible=%llu fast=%llu fallback=%llu mismatches=%llu\\n",
          (unsigned long long)s_skyCacheSeenVertices,
          (unsigned long long)s_skyCacheSeenFaces,
          (unsigned long long)s_skyCacheEligibleFaces,
          (unsigned long long)s_skyCacheFastFaces,
          (unsigned long long)s_skyCacheFallbackFaces,
          (unsigned long long)s_skyCacheMismatchFaces);
        s_skyCacheSeenVertices=s_skyCacheSeenFaces=s_skyCacheEligibleFaces=
            s_skyCacheFastFaces=s_skyCacheFallbackFaces=s_skyCacheMismatchFaces=0;
    }
}
#endif

struct DrawSkyContext
''',"cache definitions")

replace(
'''\tu32 screenBounds;
};
''',
'''\tu32 screenBounds;
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
    int cacheMode;
    int cacheReady;
    int cacheVertices;
    const struct SkyboxFace *lastFace;
#endif
};
''',"context state")

# Avoid early function accessing an incomplete struct DrawSkyContext: actual
# cache functions are placed between ctx struct and scratch, not before ctx.
start=s.index("#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)\nstruct DrawSkyProjectedVertex")
end=s.index("\nstruct DrawSkyContext",start)
stash=s[start:end]
s=s[:start]+s[end:]
anchor="\nstruct DrawSkyScratch\n"
replace(anchor,"\n"+stash+"\n"+anchor,"relocate helpers below context")

replace(
'''static void DrawSky_EmitPrimitive(u32 **primCursor, uint32_t *ot)
''',
'''#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
static void DrawSky_EmitPrimitiveCached(
    u32 **primCursor,uint32_t *ot,const struct ShortVertex *a,
    const struct ShortVertex *b,const struct ShortVertex *c,
    u32 sxy0,u32 sxy1,u32 sxy2)
{
    POLY_G3 *poly=(POLY_G3 *)*primCursor;
    CtrGpu_WriteColorCode(&poly->r0,DrawSky_ReadWord(&a->Color,0));
    CtrGpu_WritePackedXY(&poly->x0,sxy0);
    CtrGpu_WriteColorCode(&poly->r1,DrawSky_ReadWord(&b->Color,0));
    CtrGpu_WritePackedXY(&poly->x1,sxy1);
    CtrGpu_WriteColorCode(&poly->r2,DrawSky_ReadWord(&c->Color,0));
    CtrGpu_WritePackedXY(&poly->x2,sxy2);
    CtrGpu_LinkPacket24(ot,&poly->tag,poly,0x06000000);
    *primCursor=(u32 *)(poly+1);
}
#endif

static void DrawSky_EmitPrimitive(u32 **primCursor, uint32_t *ot)
''',"direct packet from projected vertices")

replace(
'''\t\tDrawSky_LoadFaceVertices(ctx, face);
\t\tgte_rtpt_b();

\t\tsxy0 = MFC2(12);
\t\tgteFlag = CFC2(31);
\t\tsxy1 = MFC2(13);
\t\tsxy2 = MFC2(14);
''',
'''#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
        int ca=0,cb=0,cc=0;
        const int cacheValid=ctx->cacheMode && DrawSky_CachedIndices(
            ctx,face,&ca,&cb,&cc);
        if(ctx->cacheMode)
        {
            ++s_skyCacheSeenFaces;
            if(cacheValid)++s_skyCacheEligibleFaces;
            ctx->lastFace=face;
        }
        if(cacheValid && ctx->cacheMode==2)
        {
            ++s_skyCacheFastFaces;
            sxy0=s_skyProjected[ca].sxy;
            sxy1=s_skyProjected[cb].sxy;
            sxy2=s_skyProjected[cc].sxy;
            if(DrawSky_IsVisible(0,sxy0,sxy1,sxy2,ctx->screenBounds))
                DrawSky_EmitPrimitiveCached(&prim,ot,
                    &ctx->verts[ca],&ctx->verts[cb],&ctx->verts[cc],
                    sxy0,sxy1,sxy2);
            continue;
        }
        if(ctx->cacheMode==2)
            ++s_skyCacheFallbackFaces;
#endif
\t\tDrawSky_LoadFaceVertices(ctx, face);
\t\tgte_rtpt_b();

\t\tsxy0 = MFC2(12);
\t\tgteFlag = CFC2(31);
\t\tsxy1 = MFC2(13);
\t\tsxy2 = MFC2(14);
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
        if(cacheValid && ctx->cacheMode==1)
        {
            s_skyCacheMismatchFaces +=
                (sxy0!=s_skyProjected[ca].sxy ||
                 sxy1!=s_skyProjected[cb].sxy ||
                 sxy2!=s_skyProjected[cc].sxy ||
                 gteFlag!=0);
        }
#endif
''',"sky cached/fallback processing")

replace(
'''\t\tctx.screenBounds = DrawSky_ReadWord(pb, 0x20);

\t\tfaceIndex = (int)(baseFaceOffset >> 2);
''',
'''\t\tctx.screenBounds = DrawSky_ReadWord(pb, 0x20);
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
        ctx.cacheMode=DrawSky_CacheMode();
        ctx.cacheVertices=sky->numVertex;
        ctx.cacheReady=0;
        ctx.lastFace=NULL;
        if(ctx.cacheMode)
            ctx.cacheReady=DrawSky_BuildProjected(sky);
#endif

\t\tfaceIndex = (int)(baseFaceOffset >> 2);
''',"build cache once per sky viewport")

replace(
'''\t\tprim = DrawSky_Piece(sky, &ctx, faceIndex, countIndex, prim);
\t}

\tprimMem->cursor = prim;
''',
'''\t\tprim = DrawSky_Piece(sky, &ctx, faceIndex, countIndex, prim);
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
        if(ctx.cacheMode)
        {
            /* Restore the exact retail last triangle's COP2 state. Other
             * drawing code sometimes observes GTE state after sky rendering. */
            if(ctx.cacheMode==2 && ctx.lastFace)
            {
                DrawSky_LoadFaceVertices(&ctx,ctx.lastFace);
                gte_rtpt_b();
            }
            DrawSky_LogCacheFrame();
        }
#endif
\t}

\tprimMem->cursor = prim;
''',"restore GTE and report")

if s==original:raise RuntimeError("No-op")
if f.read_bytes()!=raw:raise RuntimeError("Concurrent edit; stopping")
backups=root/"backups"/"sky_projection_cache_20261010"
backups.mkdir(parents=True,exist_ok=True)
dest=backups/(f.name+".before_"+hashlib.sha256(raw).hexdigest()[:12]+".bak")
if not dest.exists():dest.write_bytes(raw)
f.write_bytes(s.replace("\n",nl).encode("utf-8"))
print("BACKUP",dest)
print("PATCHED",f,"chars+",len(s)-len(original))
print("Default/no marker remains RETAIL; QA mode 1 numerical parity, mode 2 cached.")
