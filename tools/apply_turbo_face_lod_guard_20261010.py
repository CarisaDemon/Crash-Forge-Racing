"""Crash Forge experimental GPU terrain: per-face retail texture LOD guard.
No game process launches, no install, no user config edits.
Test only via debug/level_pc_gpu_lod_guard.enable on a later QA build.
"""
from pathlib import Path
import hashlib
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
src=root/"game"/"226"/"226_00_DrawLevelOvr1P.c"
raw=src.read_bytes()
line_end="\r\n" if b"\r\n" in raw else "\n"
before=raw.decode("utf-8").replace("\r\n","\n")
data=before
def patch(old,new,name):
    global data
    hits=data.count(old)
    if hits!=1:raise RuntimeError("%s: expected unique fragment, found %d"%(name,hits))
    data=data.replace(old,new,1)

patch(
"""struct DrawLevelOvr1PCompiledVertices
{
    struct LevVertex *v[9];
    u8 valid;
};""",
"""struct DrawLevelOvr1PCompiledVertices
{
    struct LevVertex *v[9];
    /* One-time retail selector decode for each 4x1 face. Live vertex
     * pointers are still authoritative, including custom vertex colors.
     * No queued native face is eligible for LOD QA unless all four bits
     * were validated while generating the immutable GPU mesh. */
    u8 nativeFaceCorner[4][4];
    u8 nativeLodFaceMask;
    u8 valid;
};""", "cached selector layout")

patch(
"""                    if(format<3 && faceSelectorValid)
                        gpuFaceTypes[qi*4u+(size_t)face]=(u8)(
                            format + (oneTriangle ? 3 : 0) + cullClass * 6);
                    for (int j = 0; j < (oneTriangle ? 3 : 6); ++j)""",
"""                    if(format<3 && faceSelectorValid)
                    {
                        gpuFaceTypes[qi*4u+(size_t)face]=(u8)(
                            format + (oneTriangle ? 3 : 0) + cullClass * 6);
                        for (int c=0;c<4;++c)
                            out[qi].nativeFaceCorner[face][c]=(u8)faceVertexIndex[c];
                        out[qi].nativeLodFaceMask|=(u8)(1u<<face);
                    }
                    for (int j = 0; j < (oneTriangle ? 3 : 6); ++j)""",
"store once-per-mesh face vertices")

old="""static int DrawLevelOvr1P_NativeGpuBypassTryQueue(
\tconst struct mesh_info *mesh,const struct QuadBlock *block)
"""
new="""/* The GPU VBO uses the first (far) texture layout for every face.
 * Retail selects ptr_texture_mid[face]+1/+2 as a function of EACH face's
 * maximum projected depth. Passing a block whose faces select different
 * textures causes wrong tunnel/wall colors even when vertices are correct.
 * This extra selection check is QA-only; it never changes retail physics,
 * collisions, geometry, or the installed executable.
 *
 * Unlike a global minZ>=1600 cutoff, this checks each face's actual four
 * vertices so an adjacent face can remain eligible when its furthest
 * corner is beyond retail's far texture LOD threshold. */
static int DrawLevelOvr1P_NativeGpuLodGuard(
    const struct mesh_info *mesh, const struct QuadBlock *block)
{
    static int checked,enabled;
    static unsigned long examined,excludedLod,excludedInvalid;
    if (!checked)
    {
        FILE *f=fopen("debug/level_pc_gpu_lod_guard.enable","rb");
        enabled=(f!=NULL);
        if(f)fclose(f);
        checked=1;
        if(enabled)
            Platform_Log("[LEVEL PC GPU] native face LOD-safe fallback enabled (test only)\\n");
    }
    if(!enabled)return 0;

    /* RenderScratch is populated by the retail ground passes. Fail closed
     * rather than using a stale threshold from a custom level. */
    const s32 threshold=DrawLevelOvr1P_RenderScratch()->textureLodDepthThreshold0;
    const uintptr_t base=(uintptr_t)sDrawLevelOvr1P_CompiledQuadBase;
    const uintptr_t addr=(uintptr_t)block;
    const size_t count=(size_t)sDrawLevelOvr1P_CompiledQuadCount;
    if(mesh==NULL || block==NULL ||
       sDrawLevelOvr1P_CompiledVertices==NULL || base==0 ||
       mesh->ptrQuadBlockArray!=sDrawLevelOvr1P_CompiledQuadBase ||
       mesh->ptrVertexArray!=sDrawLevelOvr1P_CompiledVertexBase ||
       addr<base || (addr-base)%sizeof(*block)!=0 ||
       (addr-base)/sizeof(*block)>=count ||
       threshold<=0 || threshold>65535)
    {
        ++excludedInvalid;
        return 1;
    }
    const size_t idx=(addr-base)/sizeof(*block);
    const struct DrawLevelOvr1PCompiledVertices *entry=
        &sDrawLevelOvr1P_CompiledVertices[idx];
    if(!entry->valid || entry->nativeLodFaceMask!=0xfu)
    {
        ++excludedInvalid;
        return 1;
    }

    float z[9];
    for(int i=0;i<9;++i)
    {
        const struct LevVertex *v=entry->v[i];
        if(v==NULL){++excludedInvalid;return 1;}
        z[i]=NativeRenderer_LevelPCWorldDepthQA(
             (float)v->pos.x,(float)v->pos.y,(float)v->pos.z);
    }
    ++examined;
    /* PS1 GTE SZ is integer and can saturate near the LOD boundary:
     * retain the retail path in a small 32-unit safety margin. */
    const float safeDepth=(float)threshold+32.0f;
    for(int f=0;f<4;++f)
    {
        float maxDepth=-1.0e20f;
        for(int c=0;c<4;++c)
        {
            const u8 vi=entry->nativeFaceCorner[f][c];
            if(vi>=9){++excludedInvalid;return 1;}
            if(z[vi]>maxDepth)maxDepth=z[vi];
        }
        if(!(maxDepth>=safeDepth))
        {
            ++excludedLod;
            if((examined&8191ul)==0)
                Platform_Log("[LEVEL PC GPU] LOD guard blocks=%lu retailLOD=%lu invalid=%lu\\n",
                             examined,excludedLod,excludedInvalid);
            return 1;
        }
    }
    return 0;
}

static int DrawLevelOvr1P_NativeGpuBypassTryQueue(
\tconst struct mesh_info *mesh,const struct QuadBlock *block)
"""
patch(old,new,"retail per-face LOD fallback function")

patch(
"""\tif(DrawLevelOvr1P_NativeGpuNearFallback(mesh,block))return 0;
\treturn NativeRenderer_LevelPCQueueBlock(""",
"""    if(DrawLevelOvr1P_NativeGpuNearFallback(mesh,block))return 0;
    if(DrawLevelOvr1P_NativeGpuLodGuard(mesh,block))return 0;
\treturn NativeRenderer_LevelPCQueueBlock(""", "opt-in LOD guard dispatch")

if src.read_bytes()!=raw:raise RuntimeError("Concurrent source edit, nothing written")
backups=root/"backups"/"turbo_native_face_lod_guard_20261010"
backups.mkdir(parents=True,exist_ok=True)
backup=backups/(src.name+".before_"+hashlib.sha256(raw).hexdigest()[:12]+".bak")
if not backup.exists():backup.write_bytes(raw)
src.write_bytes(data.replace("\n",line_end).encode("utf-8"))
print("BACKUP",backup)
print("PATCHED",src,"newChars",len(data)-len(before))
print("Explicit marker required: debug/level_pc_gpu_lod_guard.enable")
print("NO executable modification, process launch or game settings change")
