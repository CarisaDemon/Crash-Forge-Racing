from pathlib import Path
import hashlib,sys

root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
targets={
 "pc":root/"platform/native_level_pc.c",
 "game":root/"game/226/226_00_DrawLevelOvr1P.c",
 "header":root/"include/platform/native_renderer.h",
}
back=root/"backups/gpu_multilod_qa_20261011"
old={}
new={}
for k,path in targets.items():
    base=back/path.name
    assert base.exists(),f"Missing backup {base}"
    a=path.read_bytes()
    b=base.read_bytes()
    assert a==b,f"Source changed since backup: {path} SHA={(hashlib.sha256(a).hexdigest()[:16])} expected={(hashlib.sha256(b).hexdigest()[:16])}"
    old[k]=a
    new[k]=a.decode("utf-8")
    
def one(k,a,b,reason):
    # Preserve the source checkout's original CRLF line endings.
    if b"\r\n" in old[k]:
        a=a.replace("\r\n","\n").replace("\n","\r\n")
        b=b.replace("\r\n","\n").replace("\n","\r\n")
    data=new[k]
    c=data.count(a)
    if c!=1:
        raise ValueError(f"{k} {reason}: expected exactly 1 match, found {c}, needle={a[:120]!r}")
    new[k]=data.replace(a,b,1)
    print("PATCH",k,reason)

one("pc","#define NATIVE_LEVEL_PC_VERTS_PER_BLOCK (24)",
'''#define NATIVE_LEVEL_PC_LOD_VARIANTS (3)
#define NATIVE_LEVEL_PC_VERTS_PER_LOD (24)
#define NATIVE_LEVEL_PC_VERTS_PER_BLOCK (NATIVE_LEVEL_PC_LOD_VARIANTS * NATIVE_LEVEL_PC_VERTS_PER_LOD)''',"VBO LOD stride")
one("pc","int queued[NATIVE_LEVEL_PC_MAX_QUEUED];",
'''int queued[NATIVE_LEVEL_PC_MAX_QUEUED];
\tint queuedLod[NATIVE_LEVEL_PC_MAX_QUEUED];''',"per-block LOD")
one("pc","s_nativeLevelPC.faceType = (u8 *)malloc((size_t)blockCount * 4u);",
'''s_nativeLevelPC.faceType = (u8 *)malloc((size_t)blockCount * 4u * NATIVE_LEVEL_PC_LOD_VARIANTS);''',"face type allocation")
one("pc","memcpy(s_nativeLevelPC.faceType, faceTypes, (size_t)blockCount * 4u);",
'''memcpy(s_nativeLevelPC.faceType, faceTypes, (size_t)blockCount * 4u * NATIVE_LEVEL_PC_LOD_VARIANTS);''',"face type upload")
start=new["pc"].index("int NativeRenderer_LevelPCQueueBlock(")
end=new["pc"].index("\nstatic GLuint NativeRenderer_LevelPCCompileShader",start)
queue_orig=new["pc"][start:end]
queue_new='''/* An immutable VBO stores the three PS1 texture LOD layouts for each
 * eligible quadblock. The camera selects one complete layout per block.
 * Unsupported/mixed-depth blocks are returned to the original OT path. */
int NativeRenderer_LevelPCQueueBlockLOD(const void *meshKey, int blockIndex, int lod)
{
\tstruct NativeLevelPCMesh *pc = &s_nativeLevelPC;
\tif (!pc->valid || !NativeRenderer_LevelPCEnabled() ||
\t    meshKey != pc->meshKey || pc->viewportW == 0 ||
\t    blockIndex < 0 || blockIndex >= pc->blockCount ||
\t    lod < 0 || lod >= NATIVE_LEVEL_PC_LOD_VARIANTS)
\t\treturn 0;
\tif (pc->queueStamp &&
\t    pc->queueStamp[blockIndex] == pc->queueGeneration)
\t{
\t\t/* A block requested twice with differing LODs must not silently
\t\t * reuse the wrong material. The second caller remains retail. */
\t\tfor (int i=0;i<pc->queueCount;++i)
\t\t\tif (pc->queued[i] == blockIndex)
\t\t\t\treturn pc->queuedLod[i] == lod;
\t\treturn 0;
\t}
\tif (!pc->queueStamp)
\t{
\t\tfor (int i = 0; i < pc->queueCount; ++i)
\t\t\tif (pc->queued[i] == blockIndex)
\t\t\t\treturn pc->queuedLod[i] == lod;
\t}
\tint validFaces = 0;
\tfor (int face=0;face<4;++face)
\t\tvalidFaces += pc->faceType[
\t\t\tblockIndex * (4 * NATIVE_LEVEL_PC_LOD_VARIANTS) +
\t\t\tlod * 4 + face] < NATIVE_LEVEL_PC_MATERIAL_BUCKETS;
\tif (validFaces != 4 && !(lod == 0 && validFaces == 1))
\t\treturn 0;
\tif (pc->queueCount >= NATIVE_LEVEL_PC_MAX_QUEUED)
\t\treturn 0;
\tif (pc->queueStamp)
\t\tpc->queueStamp[blockIndex] = pc->queueGeneration;
\tpc->queued[pc->queueCount] = blockIndex;
\tpc->queuedLod[pc->queueCount] = lod;
\t++pc->queueCount;
\treturn 1;
}

int NativeRenderer_LevelPCQueueBlock(const void *meshKey, int blockIndex)
{
\treturn NativeRenderer_LevelPCQueueBlockLOD(meshKey,blockIndex,0);
}
'''
one("pc",queue_orig,queue_new,"LOD queue implementation")
one("pc","const int quad=pc->queued[i];\n\t\t\tfor (int face=0;face<4;++face)",
'''const int quad=pc->queued[i];
\t\t\tconst int lod=pc->queuedLod[i];
\t\t\tfor (int face=0;face<4;++face)''',"multidraw queued LOD")
# second loop has slightly different indent for for ...
one("pc","const int quad=pc->queued[i];\n\t\t\tfor(int face=0;face<4;++face)",
'''const int quad=pc->queued[i];
\t\t\tconst int lod=pc->queuedLod[i];
\t\t\tfor(int face=0;face<4;++face)''',"single draw queued LOD")
# Both previous replacements identical a, so after first exactly one left.
data=new["pc"]
literal="pc->faceType[quad*4+face]"
assert data.count(literal)==2,("faceType in draws",data.count(literal))
new["pc"]=data.replace(literal,
    "pc->faceType[quad*(4*NATIVE_LEVEL_PC_LOD_VARIANTS)+lod*4+face]")
print("PATCH pc all draw face types 2")
one("pc","first[bucket][at]=quad*NATIVE_LEVEL_PC_VERTS_PER_BLOCK+face*6;",
'''first[bucket][at]=quad*NATIVE_LEVEL_PC_VERTS_PER_BLOCK+
                    lod*NATIVE_LEVEL_PC_VERTS_PER_LOD+face*6;''',"multiDraw source offsets")
one("pc","quad*NATIVE_LEVEL_PC_VERTS_PER_BLOCK+face*6,vertexCount);",
'''quad*NATIVE_LEVEL_PC_VERTS_PER_BLOCK+
                    lod*NATIVE_LEVEL_PC_VERTS_PER_LOD+face*6,vertexCount);''',"single Draw source offsets")
one("pc",'''const int offset=pc->queued[i]*NATIVE_LEVEL_PC_VERTS_PER_BLOCK;
\t\tglDrawArrays(GL_TRIANGLES,offset,NATIVE_LEVEL_PC_VERTS_PER_BLOCK);''',
'''const int offset=pc->queued[i]*NATIVE_LEVEL_PC_VERTS_PER_BLOCK+
            pc->queuedLod[i]*NATIVE_LEVEL_PC_VERTS_PER_LOD;
\t\tglDrawArrays(GL_TRIANGLES,offset,NATIVE_LEVEL_PC_VERTS_PER_LOD);''',"wireframe debug only selected LOD")

one("header","int NativeRenderer_LevelPCQueueBlock(const void *meshKey, int blockIndex);",
'''int NativeRenderer_LevelPCQueueBlock(const void *meshKey, int blockIndex);
int NativeRenderer_LevelPCQueueBlockLOD(const void *meshKey, int blockIndex, int lod);''',"LOD queue header")

one("game","(NativeLevelPCVertex *)calloc(n * 24u, sizeof(*gpuVertices));",
'''(NativeLevelPCVertex *)calloc(n * 72u, sizeof(*gpuVertices));''',"static VBO allocate 3 LODs")
one("game","u8 *gpuFaceTypes = (u8 *)malloc(n * 4u);",
'''u8 *gpuFaceTypes = (u8 *)malloc(n * 12u);''',"static materials allocate 3 LODs")
one("game","if (gpuFaceTypes != NULL) memset(gpuFaceTypes, 255, n * 4u);",
'''if (gpuFaceTypes != NULL) memset(gpuFaceTypes, 255, n * 12u);''',"static material initialize 3 LODs")
one("game","gpuFaceTypes[qi*4u]=(u8)format;",
'''gpuFaceTypes[qi*12u]=(u8)format;''',"legacy far quad material")
one("game","gpuVertices[qi*24u+(size_t)j]",
'''gpuVertices[qi*72u+(size_t)j]''',"legacy far quad VBO offset")
one("game","gpuFaceTypes[qi*4u+(size_t)face]",
'''gpuFaceTypes[qi*12u+(size_t)face]''',"base material index")
one("game","gpuVertices[qi * 24u + (size_t)face * 6u + (size_t)j]",
'''gpuVertices[qi * 72u + (size_t)face * 6u + (size_t)j]''',"base VBO offset")
one("game","gpuFaceTypes[qi * 4u + (size_t)f]",
'''gpuFaceTypes[qi * 12u + (size_t)f]''',"base material validation")
one("game","memset(&gpuFaceTypes[qi * 4u], 255, 4u);",
'''memset(&gpuFaceTypes[qi * 12u], 255, 12u);''',"invalid block all LODs")
one("game","(int)(n * 24u), (int)n);",
'''(int)(n * 72u), (int)n);''',"VBO upload all LODs")
one("game",'''                if (!facesResolved)
                {
                    memset(&gpuFaceTypes[qi * 12u], 255, 12u);
                    ++staticRejectedUnresolved;
                }
            }
            Platform_Log("[LEVEL PC GPU] static eligibility:''',
'''                if (!facesResolved)
                {
                    memset(&gpuFaceTypes[qi * 12u], 255, 12u);
                    ++staticRejectedUnresolved;
                }
                else
                {
                    /* Compile GT3/GT4 vertices only ONCE. Keep immutable
                     * copies of the alternative PS1 texture atlas layout
                     * at each native quadblock LOD. Never access the next
                     * TextureLayout before validating its host pointer. */
                    for (int lod=1;lod<3;++lod)
                    {
                        memcpy(&gpuVertices[qi*72u+(size_t)lod*24u],
                            &gpuVertices[qi*72u],
                            24u*sizeof(*gpuVertices));
                        int variantValid=1;
                        for (int face=0;face<4;++face)
                        {
                            const int original=gpuFaceTypes[qi*12u+(size_t)face];
                            const struct TextureLayout *source=
                                DrawLevelOvr1P_ResolveTexturePointerChecked(
                                    (uintptr_t)staticBlock->ptr_texture_mid[face]);
                            const struct TextureLayout *alt=source ?
                                DrawLevelOvr1P_ResolveTexturePointerChecked(
                                    (uintptr_t)(source+lod)) : NULL;
                            const int format=alt ? ((alt->tpage>>7)&3) : 3;
                            if (!source || !alt || original>=18 ||
                                format>=3 || (strictStatic &&
                                (alt->tpage & 0x60u)!=0x60u))
                            {
                                variantValid=0;
                                break;
                            }
                            gpuFaceTypes[qi*12u+(size_t)lod*4u+(size_t)face]=
                                (u8)((original-original%3)+format);
                            const struct DrawLevelOvr1PFaceSelector *sel=
                                &sDrawLevelOvr1P4x1FaceSelectors[face];
                            const u32 pattern=
                                (staticBlock->draw_order_low >>
                                sel->drawOrderShift)&0x1fu;
                            if (pattern>=OVR226_SCRATCH_INIT_WORD_COUNT)
                            {
                                variantValid=0;
                                break;
                            }
                            const u32 word=R226.scratchInitTable[pattern];
                            const int flipped=((s32)(word<<8))<0;
                            const int corners=(original%6>=3)?3:6;
                            const u8 U[4]={alt->u0,alt->u1,alt->u2,alt->u3};
                            const u8 V[4]={alt->v0,alt->v1,alt->v2,alt->v3};
                            for (int j=0;j<corners;++j)
                            {
                                const int corner=faceToTriangle[j];
                                const int uv=flipped?(corner^1):corner;
                                NativeLevelPCVertex *dst=
                                    &gpuVertices[qi*72u+(size_t)lod*24u+
                                        (size_t)face*6u+(size_t)j];
                                dst->u=(float)U[uv];
                                dst->v=(float)V[uv];
                                dst->page=(float)(alt->tpage&0x1f);
                                dst->clut=(float)alt->clut;
                            }
                        }
                        if (!variantValid)
                            memset(&gpuFaceTypes[qi*12u+(size_t)lod*4u],
                                255,4u);
                    }
                }
            }
            Platform_Log("[LEVEL PC GPU] static eligibility:''',"compile LOD material variants")

# New QA LOD selection only when marker present. It must never alter normal
# gameplay or even the other experimental QA modes.
one("game","static int DrawLevelOvr1P_NativeGpuBypassTryQueue(\n",
'''/* Experimental camera LOD selection: select all 4 PS1 texture faces of a
 * static block together. Mixed variants and near-plane/LOD boundary zones
 * must remain in the original retail path (no missing road polygons). */
static int DrawLevelOvr1P_NativeGpuMultiLodQA(void)
{
    static int checked,enabled;
    if (!checked)
    {
        FILE *f=fopen("debug/level_pc_gpu_multilod_stress.enable","rb");
        enabled=f!=NULL;
        if(f)fclose(f);
        checked=1;
        if(enabled) Platform_Log("[LEVEL PC GPU] conservative 3-LOD static VBO selection QA enabled\\\\n");
    }
    return enabled && NativePerf_IsStressTestMeasuring();
}

static int DrawLevelOvr1P_NativeGpuSelectBlockLOD(
    const struct mesh_info *mesh,const struct QuadBlock *block)
{
    const uintptr_t base=(uintptr_t)sDrawLevelOvr1P_CompiledQuadBase;
    const uintptr_t ptr=(uintptr_t)block;
    if(!mesh || !block || base==0 || ptr<base ||
       mesh->ptrQuadBlockArray!=sDrawLevelOvr1P_CompiledQuadBase ||
       mesh->ptrVertexArray!=sDrawLevelOvr1P_CompiledVertexBase ||
       (ptr-base)%sizeof(*block)!=0 || !sDrawLevelOvr1P_CompiledVertices)
        return -1;
    const size_t index=(ptr-base)/sizeof(*block);
    if(index>=(size_t)sDrawLevelOvr1P_CompiledQuadCount)
        return -1;
    const struct DrawLevelOvr1PCompiledVertices *cv=
        &sDrawLevelOvr1P_CompiledVertices[index];
    if(!cv->valid || cv->nativeLodFaceMask!=0xfu)
        return -1;
    int selected=-1;
    for(int face=0;face<4;++face)
    {
        float maxZ=-1.0e20f;
        for(int c=0;c<4;++c)
        {
            const u8 vi=cv->nativeFaceCorner[face][c];
            if(vi>=9 || cv->v[vi]==NULL)
                return -1;
            const struct LevVertex *v=cv->v[vi];
            const float z=NativeRenderer_LevelPCWorldDepthQA(
                (float)v->pos.x,(float)v->pos.y,(float)v->pos.z);
            if(z>maxZ) maxZ=z;
        }
        /* Preserve retail near subdivision and avoid selecting a wrong
         * texture from approximate floating depth at PS1 LOD thresholds. */
        if(!(maxZ>=672.0f) ||
           fabsf(maxZ-1280.0f)<32.0f ||
           fabsf(maxZ-1600.0f)<32.0f)
            return -1;
        const int lod=(maxZ>=1600.0f)?0:((maxZ>=1280.0f)?1:2);
        if(selected>=0 && selected!=lod)
            return -1;
        selected=lod;
    }
    return selected;
}

static int DrawLevelOvr1P_NativeGpuBypassTryQueue(
''',"opt-in camera LOD selector")
one("game","    if(DrawLevelOvr1P_NativeGpuNearFallback(mesh,block))return 0;\n    if(DrawLevelOvr1P_NativeGpuLodGuard(mesh,block))return 0;\n\treturn NativeRenderer_LevelPCQueueBlock(\n\t\tmesh->ptrQuadBlockArray,(int)(block - mesh->ptrQuadBlockArray));",
'''    if(DrawLevelOvr1P_NativeGpuNearFallback(mesh,block))return 0;
    if(DrawLevelOvr1P_NativeGpuMultiLodQA())
    {
        static unsigned long attempts,accepted[3],mixedOrUnsafe;
        const int lod=DrawLevelOvr1P_NativeGpuSelectBlockLOD(mesh,block);
        ++attempts;
        if(lod<0)
        {
            ++mixedOrUnsafe;
            return 0;
        }
        if(!NativeRenderer_LevelPCQueueBlockLOD(mesh->ptrQuadBlockArray,
            (int)(block-mesh->ptrQuadBlockArray),lod))
        {
            ++mixedOrUnsafe;
            return 0;
        }
        ++accepted[lod];
        if((attempts&16383ul)==0)
            Platform_Log("[LEVEL PC GPU] multiLOD requests=%lu lod0=%lu lod1=%lu lod2=%lu fallback=%lu\\\\n",
                attempts,accepted[0],accepted[1],accepted[2],mixedOrUnsafe);
        return 1;
    }
    if(DrawLevelOvr1P_NativeGpuLodGuard(mesh,block))return 0;
\treturn NativeRenderer_LevelPCQueueBlock(
\t\tmesh->ptrQuadBlockArray,(int)(block - mesh->ptrQuadBlockArray));''',"select 3-LOD resident block on stress")
# Sanity counts
for k,v in new.items():
    print("READY",k,"bytes",len(v.encode()),"delta",len(v.encode())-len(old[k]))
# All checks passed: verify no concurrent edits and then update sources.
for k,path in targets.items():
    assert path.read_bytes()==old[k],f"Concurrent modification detected: {path}"
for k,path in targets.items():
    path.write_bytes(new[k].encode("utf-8"))
    print("UPDATED",str(path),"sha",hashlib.sha256(new[k].encode()).hexdigest()[:22])
print("MULTILOD_SOURCE_PATCH_APPLIED")
