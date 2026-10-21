"""Wire hidden PS1 near midpoint GPU parity (no game graphics/CPU fallback changed).
SHA-gated source modifications and checked backups. Only stress QA enabled.
"""
from pathlib import Path
import hashlib
r=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
files={
 'm':'main.c',
 'h':'include/platform/native_renderer.h',
 'pc':'platform/native_level_pc.c',
 'l':'game/226/226_00_DrawLevelOvr1P.c'}
expected={
 'm':'fd4960097e5e52a165d50b40f4da0c9626954c260e5cefeeb9483563e0e0f8b8',
 'h':'e66b8d6d852abf008dfe450591eec60dbe18b0ded52fb0fe7974b0c5a909e25f',
 'pc':'278e16a8a5e073734cec6b6dbc5090ac4eaba1a0f34ec18c3c4d77fcba498a09',
 'l':'afe5dac3c7502bc4bcf319a2fe359682ace40a3128ad20b4a268563c8950d419'}
paths={k:r/p for k,p in files.items()}
before={k:p.read_bytes() for k,p in paths.items()}
for k,data in before.items():
 assert hashlib.sha256(data).hexdigest()==expected[k],f'concurrent change {k}'
model=r/'platform/native_level_gpu_midpoint_qa.c'
assert model.exists() and model.stat().st_size>7000
back=r/'backups/gpu_level_midpoint_qa_20261010'
back.mkdir(parents=True,exist_ok=True)
for k,p in paths.items():
 q=back/(p.name+'.before')
 if q.exists(): assert q.read_bytes()==before[k],f'conflicting backup {k}'
 else:q.write_bytes(before[k])
def replace(src,old,new,k):
 eol='\r\n' if b'\r\n' in src else '\n'
 text=src.decode('utf8').replace('\r\n','\n')
 assert text.count(old)==1,f'{k} anchor mismatch {text.count(old)} {old[:90]}'
 return text.replace(old,new,1).replace('\n',eol).encode('utf8')
changed=dict(before)
changed['m']=replace(changed['m'],
 '#include "platform/native_level_gpu_projection_qa.c"',
 '#include "platform/native_level_gpu_projection_qa.c"\n#include "platform/native_level_gpu_midpoint_qa.c"',
 'm')
changed['h']=replace(changed['h'],
 'void NativeRenderer_LevelPCProjectionQAFlush(void);',
 '''void NativeRenderer_LevelPCProjectionQAFlush(void);
struct DrawLevelOvr1PScratchVertex;
void NativeRenderer_LevelPCMidpointQAReset(void);
void NativeRenderer_LevelPCMidpointQARecord(
    const struct DrawLevelOvr1PScratchVertex *a,
    const struct DrawLevelOvr1PScratchVertex *b,
    const struct DrawLevelOvr1PScratchVertex *mid);
void NativeRenderer_LevelPCMidpointQAFlush(void);''',
 'h')
changed['pc']=replace(changed['pc'],
 '\tNativeRenderer_LevelPCProjectionQAReset();',
 '\tNativeRenderer_LevelPCProjectionQAReset();\n\tNativeRenderer_LevelPCMidpointQAReset();',
 'reset')
changed['pc']=replace(changed['pc'],
 '''        NativeRenderer_LevelPCProjectionQAFlush();
        s_nativeLevelPC.queueCount=0;''',
 '''        NativeRenderer_LevelPCProjectionQAFlush();
        NativeRenderer_LevelPCMidpointQAFlush();
        s_nativeLevelPC.queueCount=0;''',
 'flush')
changed['l']=replace(changed['l'],
 '''\tCTR_GteStoreSXY(&dstMid->posScreen[0]);
\tgte_stsz(&depth);
\tDrawLevelOvr1P_StoreProjectedDepthWord(dstMid, depth);
}

static void Ovr226_800a74a0_BuildDynamicListSubdivisionFrame''',
 '''\tCTR_GteStoreSXY(&dstMid->posScreen[0]);
\tgte_stsz(&depth);
\tDrawLevelOvr1P_StoreProjectedDepthWord(dstMid, depth);
#if defined(CTR_NATIVE)
    /* GPU tessellation diagnostic after original GTE/UV/ARGB calculations:
     * no change to PS1 OT, visual output, clipping or collision. */
    NativeRenderer_LevelPCMidpointQARecord(srcA,srcB,dstMid);
#endif
}

static void Ovr226_800a74a0_BuildDynamicListSubdivisionFrame''',
 'near-midpoint')
for k,data in changed.items():
 paths[k].write_bytes(data)
 print('PATCHED',files[k],hashlib.sha256(data).hexdigest(),flush=True)
print('MIDPOINT_BACKUPS',back,flush=True)
