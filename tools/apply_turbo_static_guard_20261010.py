# Crash Forge: Racing - Stage 1 native static world cache safety and QA.
# No runtime keyboard/mouse interaction, no binary deployment.
from pathlib import Path
import shutil, hashlib, time, difflib

ROOT = Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
BACKUP = ROOT / "backups" / "turbo_native_static_guard_20261010"
TARGETS = [
    ROOT / "game" / "226" / "226_00_DrawLevelOvr1P.c",
    ROOT / "platform" / "native_level_pc.c",
    ROOT / "platform" / "native_level_gpu_projection_qa.c",
]
def replace_one(src, old, new, what):
    n=src.count(old)
    if n!=1:
        raise RuntimeError("%s expected unique match, found %d" %(what,n))
    return src.replace(old,new,1)

def sha(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()[:14]
old = {}
new = {}
newlines = {}
for p in TARGETS:
    raw=p.read_bytes()
    newlines[p] = '\r\n' if b'\r\n' in raw else '\n'
    s=raw.decode('utf-8').replace('\r\n', '\n')
    old[p]=s
    new[p]=s

main=TARGETS[0]
s=new[main]
s=replace_one(s, 
'''    /* Stage 1: precompile the world-space 3x3 topology of each quadblock into
''',
'''    /* Stage 1: precompile the world-space 3x3 topology of each quadblock into
''', 'anchor static stage') if False else s
anchor='''static void DrawLevelOvr1P_CompileLevelVertices(const struct mesh_info *mesh)
'''
helper='''/* Turbocharged-style immutable level exclusion. GPU compilation is still
 * experimental; keep animated water/scenery in the authoritative retail OT.
 * Address bounds are checked before computing a vertex index (custom maps). */
static void DrawLevelOvr1P_NativeGpuMarkAnimatedVertex(
    u8 *bits, const struct mesh_info *mesh, const struct LevVertex *vertex)
{
    if (!bits || !mesh || !vertex || mesh->numVertex <= 0)
        return;
    const uintptr_t base = (uintptr_t)mesh->ptrVertexArray;
    const uintptr_t addr = (uintptr_t)vertex;
    const size_t bytes = (size_t)mesh->numVertex * sizeof(struct LevVertex);
    if (addr < base || addr - base >= bytes)
        return;
    const size_t offset = (size_t)(addr - base);
    if (offset % sizeof(struct LevVertex) == 0)
        bits[offset / sizeof(struct LevVertex)] = 1;
}

'''
s=replace_one(s,anchor,helper+anchor,'helper insertion')
original='''        if (gpuVertices != NULL && gpuFaceTypes != NULL)
        {
            int previewTextureLod=0;
'''
replacement='''        /* Only classify/cache a level whose live asset tables match this mesh.
         * Missing metadata or allocation failures keep all terrain on PS1. */
        const struct Level *nativeGpuLevel =
            (sdata->gGT != NULL) ? sdata->gGT->level1 : NULL;
        const int nativeGpuLevelTrusted =
            nativeGpuLevel && nativeGpuLevel->ptr_mesh_info == mesh &&
            nativeGpuLevel->numWaterVertices >= 0 &&
            nativeGpuLevel->numWaterVertices <= mesh->numVertex * 2 &&
            nativeGpuLevel->numSCVert >= 0 &&
            nativeGpuLevel->numSCVert <= mesh->numVertex * 2;
        u8 *nativeAnimated = (u8 *)calloc((size_t)mesh->numVertex, 1);
        u8 *nativeWaterBlocks = (u8 *)calloc(n, 1);
        if (gpuVertices != NULL && gpuFaceTypes != NULL &&
            nativeGpuLevelTrusted && nativeAnimated != NULL &&
            nativeWaterBlocks != NULL)
        {
            /* Animations change the source vertex positions/colors after VBO
             * upload. Exclude all quadblocks referencing any such vertex. */
            for (int i = 0; nativeGpuLevel->ptr_water != NULL &&
                 i < nativeGpuLevel->numWaterVertices; ++i)
                DrawLevelOvr1P_NativeGpuMarkAnimatedVertex(
                    nativeAnimated, mesh, nativeGpuLevel->ptr_water[i].v);
            for (int i = 0; nativeGpuLevel->ptrSCVert != NULL &&
                 i < nativeGpuLevel->numSCVert; ++i)
                DrawLevelOvr1P_NativeGpuMarkAnimatedVertex(
                    nativeAnimated, mesh, nativeGpuLevel->ptrSCVert[i].v);

            /* Retail's water BSP leaf type must remain dynamic, including
             * water blocks that do not reference animated source vertices. */
            for (int i = 0; mesh->bspRoot != NULL &&
                 i < mesh->numBspNodes; ++i)
            {
                const struct BSP *leaf = &mesh->bspRoot[i];
                if ((leaf->flag & (BSP_NODE_FLAG_LEAF | BSP_LEAF_FLAG_WATER)) !=
                    (BSP_NODE_FLAG_LEAF | BSP_LEAF_FLAG_WATER) ||
                    leaf->data.leaf.ptrQuadBlockArray == NULL)
                    continue;
                const uintptr_t base = (uintptr_t)mesh->ptrQuadBlockArray;
                const uintptr_t addr = (uintptr_t)leaf->data.leaf.ptrQuadBlockArray;
                if (addr < base || addr - base >= n * sizeof(struct QuadBlock) ||
                    (addr - base) % sizeof(struct QuadBlock) != 0)
                    continue;
                const size_t start = (size_t)(addr - base) / sizeof(struct QuadBlock);
                for (int j = 0; j < leaf->data.leaf.numQuads &&
                     start + (size_t)j < n; ++j)
                    nativeWaterBlocks[start + (size_t)j] = 1;
            }
            int staticRejectedWater=0;
            int staticRejectedAnimated=0;
            int staticRejectedSelector=0;
            int staticRejectedUnresolved=0;
            int staticCandidateBlocks=0;
            int previewTextureLod=0;
'''
s=replace_one(s,original,replacement,"cache static metadata preparation")
original='''            for (size_t qi = 0; qi < n; ++qi)
            {
                if (!out[qi].valid) continue;
                if (previewLowQuad)
'''
replacement='''            for (size_t qi = 0; qi < n; ++qi)
            {
                if (!out[qi].valid) continue;
                const struct QuadBlock *staticBlock = &mesh->ptrQuadBlockArray[qi];
                if (nativeWaterBlocks[qi])
                {
                    ++staticRejectedWater;
                    continue;
                }
                int moving = 0;
                for (int j = 0; j < 9; ++j)
                    if (nativeAnimated[staticBlock->index[j]]) { moving = 1; break; }
                if (moving)
                {
                    ++staticRejectedAnimated;
                    continue;
                }
                int animatedTexture = (((uintptr_t)staticBlock->ptr_texture_low & 1u) != 0);
                for (int f = 0; f < 4; ++f)
                    animatedTexture |= (((uintptr_t)staticBlock->ptr_texture_mid[f] & 1u) != 0);
                if (animatedTexture)
                {
                    ++staticRejectedSelector;
                    continue;
                }
                ++staticCandidateBlocks;
                if (previewLowQuad)
'''
s=replace_one(s,original,replacement,"candidate mask")
original='''                }
            }
            NativeRenderer_LevelPCUpload(mesh->ptrQuadBlockArray, gpuVertices, gpuFaceTypes,
'''
replacement='''                }
                /* A replacement draw cannot silently omit one of four faces.
                 * Keep that entire block in retail unless all materials
                 * resolved. Low-LOD preview intentionally uses one face. */
                int facesResolved = 1;
                for (int f = 0; f < 4; ++f)
                    if (gpuFaceTypes[qi * 4u + (size_t)f] >= 3u)
                        facesResolved = 0;
                if (!facesResolved)
                {
                    memset(&gpuFaceTypes[qi * 4u], 255, 4u);
                    ++staticRejectedUnresolved;
                }
            }
            Platform_Log("[LEVEL PC GPU] static eligibility: candidates=%d water=%d animated=%d animatedTex=%d unresolved=%d total=%u\\\\n",
                staticCandidateBlocks,staticRejectedWater,
                staticRejectedAnimated,staticRejectedSelector,
                staticRejectedUnresolved,(unsigned)n);
            NativeRenderer_LevelPCUpload(mesh->ptrQuadBlockArray, gpuVertices, gpuFaceTypes,
'''
s=replace_one(s,original,replacement,"final strict face validation")
original='''        free(gpuVertices);
        free(gpuFaceTypes);
    }
    sDrawLevelOvr1P_CompiledVertices = out;
'''
replacement='''        if (!nativeGpuLevelTrusted)
            Platform_LogWarn("[LEVEL PC GPU] static cache not prepared: missing/mismatched live level metadata\\\\n");
        free(nativeAnimated);
        free(nativeWaterBlocks);
        free(gpuVertices);
        free(gpuFaceTypes);
    }
    sDrawLevelOvr1P_CompiledVertices = out;
'''
s=replace_one(s,original,replacement,"free guard allocations")
new[main]=s

render=TARGETS[1]
s=new[render]
oldqueue='''\tif (pc->queueCount >= NATIVE_LEVEL_PC_MAX_QUEUED)
\t\treturn 0; /* Caller MUST retain legacy PS1 rendering. */
'''
newqueue='''\t/* Never suppress retail OT on a static-cache block with missing material
\t * or animated water/vertex/texture data. The compiled face mask represents
\t * whole-block readiness; low-detail QA is a single-face special case. */
\tint validFaces = 0;
\tfor (int face = 0; face < 4; ++face)
\t\tvalidFaces += pc->faceType[blockIndex * 4 + face] < NATIVE_LEVEL_PC_TEXTURE_MODES;
\tif (validFaces != 4 && validFaces != 1)
\t\treturn 0;
\tif (pc->queueCount >= NATIVE_LEVEL_PC_MAX_QUEUED)
\t\treturn 0; /* Caller MUST retain legacy PS1 rendering. */
'''
s=replace_one(s,oldqueue,newqueue,"queue eligibility guard")
new[render]=s

qa=TARGETS[2]
s=new[qa]
oldqa='''    int invocations,candidates;
    double sumXY,sumDepth;
    float maxXY,maxDepth;
'''
newqa='''    int invocations,candidates;
    double sumXY,sumDepth;
    float maxXY,maxDepth;
    /* A GPU projection outside the display or in the GTE saturation zone
     * is not evidence of a visible mesh mismatch. Track separately. */
    int visibleSamples,visibleAbove2px,nearSamples,outsideSamples;
    double visibleSumXY;
    float visibleMaxXY;
'''
s=replace_one(s,oldqa,newqa,"QA class counters")
oldq='''        if(dz>2.0f)++s_cfrLevelGPUQA.greaterDepth2;
        ++s_cfrLevelGPUQA.compared;
'''
newq='''        if(dz>2.0f)++s_cfrLevelGPUQA.greaterDepth2;
        /* GTE clamps perspective when H >= 2*Z. Those vertices are often
         * behind the near clipping plane and distort whole-scene XY means. */
        const float screenW=s_cfrLevelGPUQA.cx*2.0f;
        const float screenH=s_cfrLevelGPUQA.cy*2.0f;
        const int nearSaturated=(float)s->referenceDepth*2.0f<=s_cfrLevelGPUQA.h+2.0f;
        const int visible=(screenW>=64.0f && screenH>=64.0f &&
            projected[i*4]>=0.0f && projected[i*4]<=screenW &&
            projected[i*4+1]>=0.0f && projected[i*4+1]<=screenH &&
            (float)s->referenceX>=0.0f && (float)s->referenceX<=screenW &&
            (float)s->referenceY>=0.0f && (float)s->referenceY<=screenH);
        if(nearSaturated) ++s_cfrLevelGPUQA.nearSamples;
        else if(!visible) ++s_cfrLevelGPUQA.outsideSamples;
        else {
            ++s_cfrLevelGPUQA.visibleSamples;
            s_cfrLevelGPUQA.visibleSumXY+=(double)(dx+dy)*0.5;
            if(maxXY>s_cfrLevelGPUQA.visibleMaxXY)
                s_cfrLevelGPUQA.visibleMaxXY=maxXY;
            if(maxXY>2.0f)++s_cfrLevelGPUQA.visibleAbove2px;
        }
        ++s_cfrLevelGPUQA.compared;
'''
s=replace_one(s,oldq,newq,"QA bucket measure")
oldtail='''            s_cfrLevelGPUQA.invocations);
    }
}
#endif
'''
newtail='''            s_cfrLevelGPUQA.invocations);
        Platform_Log("[LEVEL GPU GEOM QA] ONSCREEN visible=%d meanXY=%.3fpx maxXY=%.3fpx gt2px=%d nearSaturated=%d outOfViewport=%d (approx display bounds from center)\\\\n",
            s_cfrLevelGPUQA.visibleSamples,
            s_cfrLevelGPUQA.visibleSamples ?
                s_cfrLevelGPUQA.visibleSumXY/(double)s_cfrLevelGPUQA.visibleSamples : 0.0,
            s_cfrLevelGPUQA.visibleMaxXY,
            s_cfrLevelGPUQA.visibleAbove2px,
            s_cfrLevelGPUQA.nearSamples,
            s_cfrLevelGPUQA.outsideSamples);
    }
}
#endif
'''
s=replace_one(s,oldtail,newtail,"QA bucket report")
new[qa]=s

BACKUP.mkdir(parents=True,exist_ok=True)
# Save copies with hash and stop if already patched or expected source differs.
for p in TARGETS:
    src=old[p]
    if new[p]==src: raise RuntimeError("No-op patch: "+str(p))
    backup=BACKUP/(p.name+'.before_'+sha(src)+'.bak')
    if not backup.exists():
        shutil.copy2(p,backup)
    print("BACKUP",backup)
for p in TARGETS:
    if p.read_bytes().decode('utf-8').replace('\r\n','\n')!=old[p]:
        raise RuntimeError("Concurrent edit detected; did not write "+str(p))
for p in TARGETS:
    p.write_bytes(new[p].replace('\n',newlines[p]).encode('utf-8'))
    print("PATCHED",p.name,"old=",sha(old[p]),"new=",sha(new[p]),"delta",len(new[p])-len(old[p]))
print("DONE: original exe and installed files untouched")
