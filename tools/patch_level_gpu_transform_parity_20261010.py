"""Add stress-only GPU-resident terrain transform parity instrumentation.
Sources sha preconditions + unmodified backups, no user/game EXE replaced.
"""
from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
files={
 'main':'main.c',
 'hdr':'include/platform/native_renderer.h',
 'gte':'platform/native_gte_core.c',
 'pc':'platform/native_level_pc.c',
 'level':'game/226/226_00_DrawLevelOvr1P.c'}
sha={
 'main':'55616b80c47e5c9902f5ef72b4123bc8b5d3b3c13af470b83a90a5f30d896db9',
 'hdr':'c74183a509c23df4b930e7acfadf6807c5a1b6d96a5d75eb75461ca96fc7ee24',
 'gte':'80d623b1a041e38ab934fc2aaf7a75311a85d0e78571a06b2d765b7496071735',
 'pc':'f17c4ead7999c4efe227710310bbd076ce8d658e364d1462175887ac4762fe1e',
 'level':'dd46dcca61c48198f1f16bdde267afa0e1a44136a9b7f7b0e4ed2d1af5c8ecf4'
}
paths={k:root/name for k,name in files.items()}
orig={k:p.read_bytes() for k,p in paths.items()}
for k,x in orig.items():
 assert hashlib.sha256(x).hexdigest()==sha[k], f'CONCURRENT_SOURCE_CHANGED: {k}'
 assert paths[k].exists(),k
mod=root/'platform/native_level_gpu_projection_qa.c'
assert mod.exists() and mod.stat().st_size>8000
back=root/'backups'/'gpu_level_transform_parity_20261010'
back.mkdir(parents=True,exist_ok=True)
for k,p in paths.items():
 dst=back/(p.name+'.before')
 if dst.exists(): assert dst.read_bytes()==orig[k],f'CONFLICT_BACKUP_{k}'
 else:dst.write_bytes(orig[k])

def replace(src,old,new,key):
 eol='\r\n' if b'\r\n' in src else '\n'
 text=src.decode('utf8').replace('\r\n','\n')
 assert text.count(old)==1,f'anchor {key} count={text.count(old)} '+repr(old[:90])
 result=text.replace(old,new,1)
 return result.replace('\n',eol).encode('utf8')
sources={k:orig[k] for k in orig}
sources['main']=replace(sources['main'],
 '#include "platform/native_level_pc.c"\n#include "platform/native_gltf.c"',
 '#include "platform/native_level_pc.c"\n#include "platform/native_level_gpu_projection_qa.c"\n#include "platform/native_gltf.c"',
 'main include')
sources['hdr']=replace(sources['hdr'],
 'void NativeRenderer_LevelPCReset(void);',
 '''void NativeRenderer_LevelPCReset(void);
/* Stress-only world-space vertex GPU transform feedback against original PS1
 * projected SXY/SZ. Hidden on screen. All real rasterization remains retail. */
int NativeRenderer_LevelPCProjectionQAEnabled(void);
void NativeRenderer_LevelPCProjectionQAReset(void);
void NativeRenderer_LevelPCProjectionQAUpload(const void *meshKey,
    const void *vertexArray,int vertexCount);
void NativeRenderer_LevelPCProjectionQABegin(const void *meshKey,
    const s16 viewM[3][3],const s32 viewT[3],int screen,int wide,
    s32 offsetXQ16,s32 offsetYQ16);
void NativeRenderer_LevelPCProjectionQARecord(const void *meshKey,
    const void *vertexBase,const void *vertex,
    int sx,int sy,int depth);
void NativeRenderer_LevelPCProjectionQAFlush(void);''',
 'header API')
sources['gte']=replace(sources['gte'],
 'void NativeGTE_GetLevelPCView(s16 outM[3][3], s32 outT[3], int *screen, int *wide)\n{',
 '''void NativeGTE_GetLevelPCProjectionOrigin(s32 *x16,s32 *y16)
{
    if(x16)*x16=(s32)C2_OFX;
    if(y16)*y16=(s32)C2_OFY;
}
void NativeGTE_GetLevelPCView(s16 outM[3][3], s32 outT[3], int *screen, int *wide)
{''',
 'gte current origin')
sources['pc']=replace(sources['pc'],
 '\t\tchecked = 1;\n\t}\n\treturn mode;\n}',
 '''        if(mode==0 && NativeRenderer_LevelPCProjectionQAEnabled())
            mode=3; /* hidden transform feedback only, no framebuffer draw */
\t\tchecked = 1;
\t}
\treturn mode;
}''',
 'pc QA mode')
sources['pc']=replace(sources['pc'],
 'void NativeRenderer_LevelPCReset(void)\n{\n',
 'void NativeRenderer_LevelPCReset(void)\n{\n\tNativeRenderer_LevelPCProjectionQAReset();\n',
 'pc reset')
sources['pc']=replace(sources['pc'],
 'void NativeRenderer_LevelPCDrawQueued(void)\n{\n',
 '''void NativeRenderer_LevelPCDrawQueued(void)
{
    if(NativeRenderer_LevelPCPreviewMode()==3)
    {
        /* QA-only: compare GPU transform output with GTE without drawing. */
        NativeRenderer_LevelPCProjectionQAFlush();
        s_nativeLevelPC.queueCount=0;
        return;
    }
''',
 'pc QA flush')
sources['level']=replace(sources['level'],
 'int NativeGTE_GetStoredSubpixelFixedLocal(\n',
 'void NativeGTE_GetLevelPCProjectionOrigin(s32 *x16,s32 *y16);\nint NativeGTE_GetStoredSubpixelFixedLocal(\n',
 'level gte declaration')
sources['level']=replace(sources['level'],
 '''            NativeRenderer_LevelPCUpload(mesh->ptrQuadBlockArray, gpuVertices, gpuFaceTypes,
                (int)(n * 24u), (int)n);
            Platform_Log''',
 '''            NativeRenderer_LevelPCUpload(mesh->ptrQuadBlockArray, gpuVertices, gpuFaceTypes,
                (int)(n * 24u), (int)n);
            NativeRenderer_LevelPCProjectionQAUpload(
                mesh->ptrQuadBlockArray, mesh->ptrVertexArray, mesh->numVertex);
            Platform_Log''',
 'level GPU world upload')
s1='''\tDrawLevelOvr1P_StoreProjectedDepthWord(&projected[index0], depth0);
\tDrawLevelOvr1P_StoreProjectedDepthWord(&projected[index1], depth1);
\tDrawLevelOvr1P_StoreProjectedDepthWord(&projected[index2], depth2);
#if defined(CTR_NATIVE)
\tDrawLevelOvr1P_ProjectionCacheStore'''
n1='''\tDrawLevelOvr1P_StoreProjectedDepthWord(&projected[index0], depth0);
\tDrawLevelOvr1P_StoreProjectedDepthWord(&projected[index1], depth1);
\tDrawLevelOvr1P_StoreProjectedDepthWord(&projected[index2], depth2);
#if defined(CTR_NATIVE)
    NativeRenderer_LevelPCProjectionQARecord(sDrawLevelOvr1P_CompiledQuadBase,
        sDrawLevelOvr1P_CompiledVertexBase,vertex0,
        projected[index0].posScreen[0],projected[index0].posScreen[1],depth0);
    NativeRenderer_LevelPCProjectionQARecord(sDrawLevelOvr1P_CompiledQuadBase,
        sDrawLevelOvr1P_CompiledVertexBase,vertex1,
        projected[index1].posScreen[0],projected[index1].posScreen[1],depth1);
    NativeRenderer_LevelPCProjectionQARecord(sDrawLevelOvr1P_CompiledQuadBase,
        sDrawLevelOvr1P_CompiledVertexBase,vertex2,
        projected[index2].posScreen[0],projected[index2].posScreen[1],depth2);
\tDrawLevelOvr1P_ProjectionCacheStore'''
sources['level']=replace(sources['level'],s1,n1,'full dynamic low triple')
s2='''\tDrawLevelOvr1P_SetProjectedDepth(&projected[index0], depth0, DRAW_LEVEL_OVR1P_CLIP_BYTES_RENDERED);
\tDrawLevelOvr1P_SetProjectedDepth(&projected[index1], depth1, DRAW_LEVEL_OVR1P_CLIP_BYTES_RENDERED);
\tDrawLevelOvr1P_SetProjectedDepth(&projected[index2], depth2, DRAW_LEVEL_OVR1P_CLIP_BYTES_RENDERED);
#if defined(CTR_NATIVE)
\tDrawLevelOvr1P_ProjectionCacheStore'''
n2='''\tDrawLevelOvr1P_SetProjectedDepth(&projected[index0], depth0, DRAW_LEVEL_OVR1P_CLIP_BYTES_RENDERED);
\tDrawLevelOvr1P_SetProjectedDepth(&projected[index1], depth1, DRAW_LEVEL_OVR1P_CLIP_BYTES_RENDERED);
\tDrawLevelOvr1P_SetProjectedDepth(&projected[index2], depth2, DRAW_LEVEL_OVR1P_CLIP_BYTES_RENDERED);
#if defined(CTR_NATIVE)
    NativeRenderer_LevelPCProjectionQARecord(sDrawLevelOvr1P_CompiledQuadBase,
        sDrawLevelOvr1P_CompiledVertexBase,vertex0,
        projected[index0].posScreen[0],projected[index0].posScreen[1],depth0);
    NativeRenderer_LevelPCProjectionQARecord(sDrawLevelOvr1P_CompiledQuadBase,
        sDrawLevelOvr1P_CompiledVertexBase,vertex1,
        projected[index1].posScreen[0],projected[index1].posScreen[1],depth1);
    NativeRenderer_LevelPCProjectionQARecord(sDrawLevelOvr1P_CompiledQuadBase,
        sDrawLevelOvr1P_CompiledVertexBase,vertex2,
        projected[index2].posScreen[0],projected[index2].posScreen[1],depth2);
\tDrawLevelOvr1P_ProjectionCacheStore'''
sources['level']=replace(sources['level'],s2,n2,'rendered triple')
sources['level']=replace(sources['level'],
 '''\t\tNativeRenderer_LevelPCBeginFrame(
\t\t\tmesh->ptrQuadBlockArray, viewM, viewT,
\t\t\tnativeScreen, 320, 240, nativeWide);
\t}''',
 '''\t\tNativeRenderer_LevelPCBeginFrame(
\t\t\tmesh->ptrQuadBlockArray, viewM, viewT,
\t\t\tnativeScreen, 320, 240, nativeWide);
        s32 originX=0,originY=0;
        NativeGTE_GetLevelPCProjectionOrigin(&originX,&originY);
        NativeRenderer_LevelPCProjectionQABegin(
            mesh->ptrQuadBlockArray,viewM,viewT,
            nativeScreen,nativeWide,originX,originY);
\t}''',
 'frame camera snapshot')
for k,contents in sources.items():
 paths[k].write_bytes(contents)
 print('PATCHED',files[k],hashlib.sha256(contents).hexdigest(),flush=True)
print('SAVED_BACKUPS',back,flush=True)
