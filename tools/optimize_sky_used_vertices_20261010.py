"""Stage 9B: precompute sky GTE only for vertices in four visible sky segments.
Versioned backup; exact anchor match; no changes in default runtime.
"""
from pathlib import Path
import hashlib
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
p=root/"game"/"DrawSky.c"
raw=p.read_bytes()
nl="\r\n" if b"\r\n" in raw else "\n"
s=raw.decode("utf-8").replace("\r\n","\n")
begin=s.index("static int DrawSky_BuildProjected(")
end=s.index("\nstatic int DrawSky_CachedIndices(",begin)
old=s[begin:end]
new=r'''static void DrawSky_ProjectCacheBatch(
    const struct Skybox *sky,const int indices[3],int count)
{
    /* Reuse one PS1 RTPT for up to three unique vertices, and retain only
     * all-flag-clear values. Odd remaining lanes repeat the final index. */
    const int aIndex=indices[0];
    const int bIndex=indices[count>1?1:0];
    const int cIndex=indices[count>2?2:count-1];
    const struct ShortVertex *a=&sky->ptrVertex[aIndex];
    const struct ShortVertex *b=&sky->ptrVertex[bIndex];
    const struct ShortVertex *c=&sky->ptrVertex[cIndex];
    MTC2(*(const u32 *)(const void *)&a->Position,0);
    MTC2(*((const u32 *)(const void *)&a->Position+1),1);
    MTC2(*(const u32 *)(const void *)&b->Position,2);
    MTC2(*((const u32 *)(const void *)&b->Position+1),3);
    MTC2(*(const u32 *)(const void *)&c->Position,4);
    MTC2(*((const u32 *)(const void *)&c->Position+1),5);
    gte_rtpt_b();
    const u8 good=(u8)(CFC2(31)==0);
    s_skyProjected[aIndex].sxy=MFC2(12);
    s_skyProjected[aIndex].valid=good;
    if(count>1)
    {
        s_skyProjected[bIndex].sxy=MFC2(13);
        s_skyProjected[bIndex].valid=good;
    }
    if(count>2)
    {
        s_skyProjected[cIndex].sxy=MFC2(14);
        s_skyProjected[cIndex].valid=good;
    }
}

static int DrawSky_BuildProjected(
    const struct Skybox *sky,u32 baseFaceOffset,u32 baseCountOffset)
{
    const int n=sky->numVertex;
    if(n<=0 || n>5461 || !sky->ptrVertex)return 0;
    if(s_skyProjectedCapacity<n)
    {
        struct DrawSkyProjectedVertex *p=(struct DrawSkyProjectedVertex *)
            realloc(s_skyProjected,(size_t)n*sizeof(*p));
        if(!p)return 0;
        s_skyProjected=p;
        s_skyProjectedCapacity=n;
    }
    /* There are eight authored skybox sectors; retail draws four per camera
     * azimuth. Most skybox vertices are unused this frame. Read only the
     * same four sector lists as DrawSky_Full and flag referenced indices. */
    for(int i=0;i<n;++i)s_skyProjected[i].valid=0;
    static const u32 faceOffsets[4]={0u,4u,28u,24u};
    static const u32 countOffsets[4]={0u,2u,14u,12u};
    const u32 stride=(u32)sizeof(struct ShortVertex);
    for(int sector=0;sector<4;++sector)
    {
        const u32 fi=((baseFaceOffset+faceOffsets[sector])&0x1cu)>>2;
        const u32 ci=((baseCountOffset+countOffsets[sector])&0xeu)>>1;
        const u32 count=(u16)sky->numFaces[ci];
        const struct SkyboxFace *faces=sky->ptrFaces[fi];
        if(count>8192 || (count && faces==NULL))return 0;
        for(u32 j=0;j<count;++j)
        {
            const struct SkyboxFace *f=&faces[j];
            const u32 offsets[3]={f->A,f->B,f->C};
            for(int v=0;v<3;++v)
            {
                const u32 offset=offsets[v];
                if(offset%stride==0 && offset/stride<(u32)n)
                    s_skyProjected[offset/stride].valid=2;
            }
        }
    }
    int packed[3]={0,0,0},count=0;
    int unique=0;
    for(int i=0;i<n;++i)
    {
        if(s_skyProjected[i].valid!=2)continue;
        packed[count++]=i;
        ++unique;
        if(count==3)
        {
            DrawSky_ProjectCacheBatch(sky,packed,3);
            count=0;
        }
    }
    if(count)DrawSky_ProjectCacheBatch(sky,packed,count);
    s_skyCacheSeenVertices+=(u64)unique;
    return 1;
}''';
if "DrawSky_ProjectCacheBatch" in s:
 raise RuntimeError("Patch apparently already installed")
s=s[:begin]+new+s[end:]
needle="ctx.cacheReady=DrawSky_BuildProjected(sky);"
if s.count(needle)!=1:raise RuntimeError("Missing exact sky cache call")
s=s.replace(needle,"ctx.cacheReady=DrawSky_BuildProjected(sky,baseFaceOffset,baseCountOffset);",1)
if p.read_bytes()!=raw:raise RuntimeError("Concurrent write; stop")
backup=root/"backups"/"sky_projection_cache_used_vertices_20261010"
backup.mkdir(parents=True,exist_ok=True)
dest=backup/(p.name+".before_"+hashlib.sha256(raw).hexdigest()[:12]+".bak")
if not dest.exists():dest.write_bytes(raw)
p.write_bytes(s.replace("\n",nl).encode("utf-8"))
print("BACKUP",dest)
print("PATCHED",p.name,"saved all-vertices prepass; now only references four visible sectors")
