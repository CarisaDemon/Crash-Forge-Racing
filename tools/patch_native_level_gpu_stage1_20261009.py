from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
bak=root/'backups'/'native_pc_level_20261009'
bak.mkdir(exist_ok=True,parents=True)
changes={}
for name in ('main.c','platform/native_renderer.c','include/platform/native_renderer.h','game/226/226_00_DrawLevelOvr1P.c'):
    p=root/name
    raw=p.read_bytes()
    saved=bak/(p.name+'.original')
    if not saved.exists():saved.write_bytes(raw)
    assert saved.read_bytes()==raw, 'Backup does not match: '+str(p)
    changes[name]=raw.decode('utf-8').replace('\r\n','\n')
    print('BACKUP',saved,'sha256',hashlib.sha256(raw).hexdigest())

def once(src,needle,replacement,label):
    assert src.count(needle)==1,(label,src.count(needle))
    return src.replace(needle,replacement,1)

m=changes['main.c']
m=once(m,'#include "platform/native_renderer.c"',
    '#include "platform/native_renderer.c"\n#include "platform/native_level_pc.c"',
    'main native renderer inclusion')
changes['main.c']=m

h=changes['include/platform/native_renderer.h']
h=once(h,
    'int NativeRenderer_LevelPCUpload(const void *meshKey, const NativeLevelPCVertex *vertices, int vertexCount, int blockCount);',
    'int NativeRenderer_LevelPCEnabled(void);\nint NativeRenderer_LevelPCUpload(const void *meshKey, const NativeLevelPCVertex *vertices, int vertexCount, int blockCount);',
    'header native level enable prototype')
changes['include/platform/native_renderer.h']=h

r=changes['platform/native_renderer.c']
r=once(r,
'''void NativeRenderer_Shutdown(void)
{
	if (s_gpuTimerOpenIndex >= 0)''',
'''void NativeRenderer_Shutdown(void)
{
	/* Resident track geometry is owned by this GL context. */
	NativeRenderer_LevelPCReset();
	if (s_gpuTimerOpenIndex >= 0)''','renderer shutdown')
r=once(r,
'''void NativeRenderer_EndScene(void)
{
	s_framebufferNeedsUpdate = 1;''',
'''void NativeRenderer_EndScene(void)
{
	/* Explicit opt-in preview overlays only a handful of compiled blocks
	 * after the retail OT finishes. There is no extra draw by default. */
	NativeRenderer_LevelPCDrawQueued();
	s_framebufferNeedsUpdate = 1;''','renderer end scene')
changes['platform/native_renderer.c']=r

s=changes['game/226/226_00_DrawLevelOvr1P.c']
# Reuse already-validated 9-vertex pointers, never follow external texture pointers here.
needle='''    sDrawLevelOvr1P_CompiledVertices = out;
    sDrawLevelOvr1P_CompiledQuadBase = mesh->ptrQuadBlockArray;'''
inject='''    /* Stage 1: precompile the world-space 3x3 topology of each quadblock into
     * GPU-resident triangles for native renderer validation. Still draw ALL
     * retail geometry; replacement awaits camera/texture/OT visual QA.
     * Texture, water and animated positions are intentionally not captured
     * here because retail live render remains authoritative. */
    if (NativeRenderer_LevelPCEnabled() && n <= 16384)
    {
        static const u8 faceToTriangle[6] = {0, 1, 3, 1, 2, 3};
        NativeLevelPCVertex *gpuVertices =
            (NativeLevelPCVertex *)calloc(n * 24u, sizeof(*gpuVertices));
        if (gpuVertices != NULL)
        {
            for (size_t qi = 0; qi < n; ++qi)
            {
                if (!out[qi].valid) continue;
                for (int face = 0; face < 4; ++face)
                {
                    for (int j = 0; j < 6; ++j)
                    {
                        const int gridIndex = sDrawLevelOvr1PGridFaceIndices[face][faceToTriangle[j]];
                        const struct LevVertex *v = out[qi].v[gridIndex];
                        NativeLevelPCVertex *dst = &gpuVertices[qi * 24u + (size_t)face * 6u + (size_t)j];
                        dst->x = (float)v->pos.x;
                        dst->y = (float)v->pos.y;
                        dst->z = (float)v->pos.z;
                        dst->r = v->color_hi[0];
                        dst->g = v->color_hi[1];
                        dst->b = v->color_hi[2];
                        dst->a = 255;
                    }
                }
            }
            NativeRenderer_LevelPCUpload(mesh->ptrQuadBlockArray, gpuVertices, (int)(n * 24u), (int)n);
            free(gpuVertices);
        }
    }
    sDrawLevelOvr1P_CompiledVertices = out;
    sDrawLevelOvr1P_CompiledQuadBase = mesh->ptrQuadBlockArray;'''
s=once(s,needle,inject,'gpu upload from predecode')
s=once(s,
'''    if (index >= (size_t)sDrawLevelOvr1P_CompiledQuadCount ||
        !sDrawLevelOvr1P_CompiledVertices[index].valid)
        return NULL;
    return sDrawLevelOvr1P_CompiledVertices[index].v;''',
'''    if (index >= (size_t)sDrawLevelOvr1P_CompiledQuadCount ||
        !sDrawLevelOvr1P_CompiledVertices[index].valid)
        return NULL;
    /* A visible quadblock already selected by retail BSP can be queued for
     * the optional native VBO overlay without touching its OT packets. */
    if (NativeRenderer_LevelPCEnabled())
        NativeRenderer_LevelPCQueueBlock(sDrawLevelOvr1P_CompiledQuadBase, (int)index);
    return sDrawLevelOvr1P_CompiledVertices[index].v;''','quad visibility predecode')
# Track camera at the moment legacy GTE registers have been seeded.
anchor='''	Ovr226_800a0d34_SetEntryGteAndCameraScratch(pb);
#if defined(CTR_NATIVE)
	DrawLevelOvr1P_BeginProjectionCache(mesh, pb);
#endif'''
camera='''	Ovr226_800a0d34_SetEntryGteAndCameraScratch(pb);
#if defined(CTR_NATIVE)
	if (NativeRenderer_LevelPCEnabled())
	{
		const s16 viewM[3][3] = {
			{(s16)C2_R11, (s16)C2_R12, (s16)C2_R13},
			{(s16)C2_R21, (s16)C2_R22, (s16)C2_R23},
			{(s16)C2_R31, (s16)C2_R32, (s16)C2_R33}
		};
		const s32 viewT[3] = {(s32)C2_TRX, (s32)C2_TRY, (s32)C2_TRZ};
		NativeRenderer_LevelPCBeginFrame(
			mesh->ptrQuadBlockArray, viewM, viewT,
			pb->distanceToScreen_PREV,
			activeDispEnv.disp.w, activeDispEnv.disp.h,
			NativeGTE_GetWideModeCached());
	}
	DrawLevelOvr1P_BeginProjectionCache(mesh, pb);
#endif'''
s=once(s,anchor,camera,'camera frame begin')
changes['game/226/226_00_DrawLevelOvr1P.c']=s

for name,s in changes.items():
    p=root/name
    p.write_bytes(s.replace('\n','\r\n').encode('utf-8'))
    print('PATCHED',name,'sha256',hashlib.sha256(p.read_bytes()).hexdigest())

print('LINKED_STAGE1_GPU_CACHE_AND_DEBUG_OVERLAY_ONLY; GAME_NOT_RUN')
