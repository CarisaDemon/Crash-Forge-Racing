"""Experimental per-face native terrain winding and material bucketing.
Three cull classes exactly follow Turbocharged static cache: double-sided,
normal, reversed. Never activates in normal gameplay; opt-in stress marker only.
"""
from pathlib import Path
import hashlib
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
game=root/"game"/"226"/"226_00_DrawLevelOvr1P.c"
rdr=root/"platform"/"native_level_pc.c"
targets=(game,rdr)
raw={p:p.read_bytes() for p in targets}
old={p:raw[p].decode("utf-8").replace("\r\n","\n") for p in targets}
new=dict(old)
def patch(p,a,b,label):
 s=new[p]
 count=s.count(a)
 if count!=1:raise RuntimeError("%s: expected unique match, got %d"%(label,count))
 new[p]=s.replace(a,b,1)

patch(game,
'''                    int oneTriangle=0;
                    if (faceSelectorValid)
''',
'''                    int oneTriangle=0;
                    int reverseWinding=0;
                    if (faceSelectorValid)
''',"face winding var")
patch(game,
'''                        oneTriangle=(tableWord&0x80u)!=0;
                        for (int c=0;c<4;++c)
''',
'''                        oneTriangle=(tableWord&0x80u)!=0;
                        reverseWinding=(tableWord&0x80000000u)!=0;
                        for (int c=0;c<4;++c)
''',"reverse bit31")
patch(game,
'''                    /* One byte packs texture format [0..2] and primitive shape.
                     * [0..2]=GT4, [3..5]=GT3, 255=unsafe/ineligible. */
                    if(format<3 && faceSelectorValid)
                        gpuFaceTypes[qi*4u+(size_t)face]=(u8)(format + (oneTriangle ? 3 : 0));
''',
'''                    /* Static native geometry buckets match Turbocharged:
                     * [0..2] texture format, [0/1] GT4/GT3,
                     * [0..2] cull both/normal/reversed. 255=ineligible.
                     * The retail per-face scratch selector determines
                     * triangle count AND winding. */
                    const int bothSides=
                        (staticBlock->draw_order_low & QUADBLOCK_DRAW_ORDER_LOW_DOUBLE_SIDED)!=0;
                    const int cullClass=bothSides ? 0 : (reverseWinding ? 2 : 1);
                    if(format<3 && faceSelectorValid)
                        gpuFaceTypes[qi*4u+(size_t)face]=(u8)(
                            format + (oneTriangle ? 3 : 0) + cullClass * 6);
''',"encode culling class")
patch(game,
'''                    if (gpuFaceTypes[qi * 4u + (size_t)f] >= 6u)
''',
'''                    if (gpuFaceTypes[qi * 4u + (size_t)f] >= 18u)
''',"complete block all face classes")

patch(rdr,
'''#define NATIVE_LEVEL_PC_FACE_MODES (NATIVE_LEVEL_PC_TEXTURE_MODES * 2)
''',
'''#define NATIVE_LEVEL_PC_FACE_MODES (NATIVE_LEVEL_PC_TEXTURE_MODES * 2)
#define NATIVE_LEVEL_PC_MATERIAL_BUCKETS (NATIVE_LEVEL_PC_FACE_MODES * 3)
''',"bucket count")
patch(rdr,
'''validFaces += pc->faceType[blockIndex * 4 + face] < NATIVE_LEVEL_PC_FACE_MODES;
''',
'''validFaces += pc->faceType[blockIndex * 4 + face] < NATIVE_LEVEL_PC_MATERIAL_BUCKETS;
''',"queue accepts all bucket types")

patch(rdr,
'''static void NativeRenderer_LevelPCDrawTextured(void)
''',
'''/* Per-face cull toggle is confined to GPU stress QA. Normal retail rendering
 * and default native fallback are unchanged. */
static int NativeRenderer_LevelPCPerFaceCullQA(void)
{
    static int checked,enabled;
    if (!checked)
    {
        FILE *f=fopen("debug/level_pc_gpu_per_face_cull_stress.enable","rb");
        enabled=f!=NULL;
        if (f)fclose(f);
        checked=1;
    }
    return enabled && NativePerf_IsStressTestMeasuring();
}

static void NativeRenderer_LevelPCDrawTextured(void)
''',"stress-only toggle")
patch(rdr,
'''	const int faceCullQA=nativeDepthQA ? NativeRenderer_LevelPCStressCullModeQA() : 0;
''',
'''	const int faceCullQA=nativeDepthQA ? NativeRenderer_LevelPCStressCullModeQA() : 0;
	const int perFaceCullQA=nativeDepthQA ? NativeRenderer_LevelPCPerFaceCullQA() : 0;
''',"local cull toggle")
# There are precisely two cull save/restore sites: replace each using context.
patch(rdr,
'''\tGLboolean wasScissor=glIsEnabled(GL_SCISSOR_TEST);
\tif(faceCullQA)
''',
'''\tGLboolean wasScissor=glIsEnabled(GL_SCISSOR_TEST);
\tif(faceCullQA || perFaceCullQA)
''',"save GL winding states")
patch(rdr,
'''\tif(faceCullQA)
\t{
\t\tglCullFace((GLenum)oldCullFaceMode);
\t\tglFrontFace((GLenum)oldFrontFace);
\t}
''',
'''\tif(faceCullQA || perFaceCullQA)
\t{
\t\tglCullFace((GLenum)oldCullFaceMode);
\t\tglFrontFace((GLenum)oldFrontFace);
\t}
''',"restore GL winding states")

patch(rdr,
'''\t\tGLint first[NATIVE_LEVEL_PC_TEXTURE_MODES][NATIVE_LEVEL_PC_MAX_QUEUED*4];
\t\tGLsizei count[NATIVE_LEVEL_PC_TEXTURE_MODES][NATIVE_LEVEL_PC_MAX_QUEUED*4];
\t\tint num[NATIVE_LEVEL_PC_TEXTURE_MODES]={0,0,0};
''',
'''\t\tGLint first[NATIVE_LEVEL_PC_TEXTURE_MODES*3][NATIVE_LEVEL_PC_MAX_QUEUED*4];
\t\tGLsizei count[NATIVE_LEVEL_PC_TEXTURE_MODES*3][NATIVE_LEVEL_PC_MAX_QUEUED*4];
\t\tint num[NATIVE_LEVEL_PC_TEXTURE_MODES*3]={0};
''',"material draw range arrays")

patch(rdr,
'''\t\t\t\tconst int encoded=pc->faceType[quad*4+face];
\t\t\t\tif (encoded>=NATIVE_LEVEL_PC_FACE_MODES) continue;
\t\t\t\tconst int mode=encoded % NATIVE_LEVEL_PC_TEXTURE_MODES;
\t\t\t\tconst int vertexCount=(encoded>=NATIVE_LEVEL_PC_TEXTURE_MODES)?3:6;
\t\t\t\tconst int at=num[mode]++;
\t\t\t\tfirst[mode][at]=quad*NATIVE_LEVEL_PC_VERTS_PER_BLOCK+face*6;
\t\t\t\tcount[mode][at]=vertexCount;
''',
'''\t\t\t\tconst int encoded=pc->faceType[quad*4+face];
\t\t\t\tif (encoded>=NATIVE_LEVEL_PC_MATERIAL_BUCKETS) continue;
\t\t\t\tconst int primitive=encoded%NATIVE_LEVEL_PC_FACE_MODES;
\t\t\t\tconst int mode=primitive%NATIVE_LEVEL_PC_TEXTURE_MODES;
\t\t\t\tconst int vertexCount=(primitive>=NATIVE_LEVEL_PC_TEXTURE_MODES)?3:6;
\t\t\t\tconst int cull=encoded/NATIVE_LEVEL_PC_FACE_MODES;
\t\t\t\tconst int bucket=mode*3+(perFaceCullQA ? cull : 0);
\t\t\t\tconst int at=num[bucket]++;
\t\t\t\tfirst[bucket][at]=quad*NATIVE_LEVEL_PC_VERTS_PER_BLOCK+face*6;
\t\t\t\tcount[bucket][at]=vertexCount;
''',"multidraw per-material ranges")

patch(rdr,
'''\t\tfor (int mode=0;mode<NATIVE_LEVEL_PC_TEXTURE_MODES;++mode)
\t\t{
\t\t\tif (!num[mode]) continue;
\t\t\tif (!NativeRenderer_LevelPCEnsureMaterialShader(mode)) continue;
''',
'''\t\tfor (int bucket=0;bucket<NATIVE_LEVEL_PC_TEXTURE_MODES*3;++bucket)
\t\t{
\t\t\tif (!num[bucket]) continue;
\t\t\tconst int mode=bucket/3;
\t\t\tconst int cull=bucket%3;
\t\t\tif (perFaceCullQA)
\t\t\t{
\t\t\t\tif (cull==0)glDisable(GL_CULL_FACE);
\t\t\t\telse
\t\t\t\t{
\t\t\t\t\tglEnable(GL_CULL_FACE);
\t\t\t\t\tglCullFace(GL_BACK);
\t\t\t\t\tglFrontFace(cull==1 ? GL_CCW : GL_CW);
\t\t\t\t}
\t\t\t}
\t\t\tif (!NativeRenderer_LevelPCEnsureMaterialShader(mode)) continue;
''',"render grouped per cull")
patch(rdr,
'''\t\t\tglMultiDrawArrays(GL_TRIANGLES,first[mode],count[mode],num[mode]);
\t\t\tpreviewDriverDraws++;
\t\t\tpreviewFaces+=(u64)num[mode];
''',
'''\t\t\tglMultiDrawArrays(GL_TRIANGLES,first[bucket],count[bucket],num[bucket]);
\t\t\tpreviewDriverDraws++;
\t\t\tpreviewFaces+=(u64)num[bucket];
''',"bind grouped first/count")

patch(rdr,
'''\t\t\t\tconst int encoded=pc->faceType[quad*4+face];
\t\t\t\tif (encoded>=NATIVE_LEVEL_PC_FACE_MODES) continue;
\t\t\t\tconst int mode=encoded % NATIVE_LEVEL_PC_TEXTURE_MODES;
\t\t\t\tconst int vertexCount=(encoded>=NATIVE_LEVEL_PC_TEXTURE_MODES)?3:6;
\t\t\t\tif (!NativeRenderer_LevelPCEnsureMaterialShader(mode)) continue;
''',
'''\t\t\t\tconst int encoded=pc->faceType[quad*4+face];
\t\t\t\tif (encoded>=NATIVE_LEVEL_PC_MATERIAL_BUCKETS) continue;
\t\t\t\tconst int primitive=encoded%NATIVE_LEVEL_PC_FACE_MODES;
\t\t\t\tconst int mode=primitive%NATIVE_LEVEL_PC_TEXTURE_MODES;
\t\t\t\tconst int vertexCount=(primitive>=NATIVE_LEVEL_PC_TEXTURE_MODES)?3:6;
\t\t\t\tconst int cull=encoded/NATIVE_LEVEL_PC_FACE_MODES;
\t\t\t\tif(perFaceCullQA)
\t\t\t\t{
\t\t\t\t\tif(cull==0)glDisable(GL_CULL_FACE);
\t\t\t\t\telse
\t\t\t\t\t{
\t\t\t\t\t\tglEnable(GL_CULL_FACE);
\t\t\t\t\t\tglCullFace(GL_BACK);
\t\t\t\t\t\tglFrontFace(cull==1 ? GL_CCW : GL_CW);
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\tif (!NativeRenderer_LevelPCEnsureMaterialShader(mode)) continue;
''',"single draw per-face QA fallback")
for p in targets:
    if p.read_bytes()!=raw[p]:raise RuntimeError("Concurrent edit: "+str(p))
    if new[p]==old[p]:raise RuntimeError("No changes "+str(p))
backups=root/"backups"/"turbo_native_material_cull_20261010"
backups.mkdir(parents=True,exist_ok=True)
for p in targets:
    dest=backups/(p.name+".before_"+hashlib.sha256(raw[p]).hexdigest()[:12]+".bak")
    if not dest.exists():dest.write_bytes(raw[p])
    print("BACKUP",dest)
for p in targets:
    newline="\r\n" if b"\r\n" in raw[p] else "\n"
    p.write_bytes(new[p].replace("\n",newline).encode("utf-8"))
    print("PATCHED",p.name,"added characters",len(new[p])-len(old[p]))
print("DONE: default retail unchanged; opt-in per-face cull stress only")
