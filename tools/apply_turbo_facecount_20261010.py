"""Restore original CTR triangle-vs-quad face topology in experimental native VBO.
This is an opt-in renderer QA patch, not a default renderer replacement.
Keeps vertex stride and draw-range offsets unchanged. Makes backups before writing.
"""
from pathlib import Path
import shutil, hashlib
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
main=root/"game"/"226"/"226_00_DrawLevelOvr1P.c"
renderer=root/"platform"/"native_level_pc.c"
backup=root/"backups"/"turbo_native_facecount_20261010"
targets=[main,renderer]
original={p:p.read_bytes() for p in targets}
def normalized(p):return original[p].decode("utf-8").replace("\r\n","\n")
new={p:normalized(p) for p in targets}
def only(p,old,newtext,label):
    s=new[p]
    n=s.count(old)
    if n!=1:raise RuntimeError("%s exact match expected 1, got %s"%(label,n))
    new[p]=s.replace(old,newtext,1)

only(main,
'''                    int uvFlipped=0;
                    if (faceSelectorValid)
''',
'''                    int uvFlipped=0;
                    int oneTriangle=0;
                    if (faceSelectorValid)
''',"introduce triangle shape")

only(main,
'''                        const u32 tableWord=R226.scratchInitTable[patternIndex];
                        uvFlipped=((s32)(tableWord<<8))<0;
''',
'''                        const u32 tableWord=R226.scratchInitTable[patternIndex];
                        uvFlipped=((s32)(tableWord<<8))<0;
                        /* CTR retail table bit 7: GT3, not GT4.
                         * Do not draw a fabricated second triangle. */
                        oneTriangle=(tableWord&0x80u)!=0;
''',"decode retail table GT3 flag")

only(main,
'''            int selectorUvFlipped=0;
''',
'''            int selectorUvFlipped=0;
            int selectorSingleTriangles=0;
''',"shape counter")

only(main,
'''                        if(uvFlipped)++selectorUvFlipped;
''',
'''                        if(uvFlipped)++selectorUvFlipped;
                        if(oneTriangle)++selectorSingleTriangles;
''',"count retail GT3s")

only(main,
'''                    int format=tex?((tex->tpage>>7)&3):3;
                    if(format<3) gpuFaceTypes[qi*4u+(size_t)face]=(u8)format;
                    for (int j = 0; j < 6; ++j)
''',
'''                    int format=tex?((tex->tpage>>7)&3):3;
                    /* One byte packs texture format [0..2] and primitive shape.
                     * [0..2]=GT4, [3..5]=GT3, 255=unsafe/ineligible. */
                    if(format<3 && faceSelectorValid)
                        gpuFaceTypes[qi*4u+(size_t)face]=(u8)(format + (oneTriangle ? 3 : 0));
                    for (int j = 0; j < (oneTriangle ? 3 : 6); ++j)
''',"metadata GT3 and emit count")

only(main,
'''                    if (gpuFaceTypes[qi * 4u + (size_t)f] >= 3u)
''',
'''                    if (gpuFaceTypes[qi * 4u + (size_t)f] >= 6u)
''',"whole block completeness")

only(main,
'''            Platform_Log("[LEVEL PC GPU] static eligibility: candidates=%d water=%d animated=%d animatedTex=%d unresolved=%d total=%u\\n",
                staticCandidateBlocks,staticRejectedWater,
                staticRejectedAnimated,staticRejectedSelector,
                staticRejectedUnresolved,(unsigned)n);
''',
'''            Platform_Log("[LEVEL PC GPU] static eligibility: candidates=%d water=%d animated=%d animatedTex=%d unresolved=%d total=%u GT3faces=%d\\n",
                staticCandidateBlocks,staticRejectedWater,
                staticRejectedAnimated,staticRejectedSelector,
                staticRejectedUnresolved,(unsigned)n,selectorSingleTriangles);
''',"GT3 log counter")

only(renderer,
'''#define NATIVE_LEVEL_PC_TEXTURE_MODES (3)
''',
'''#define NATIVE_LEVEL_PC_TEXTURE_MODES (3)
#define NATIVE_LEVEL_PC_FACE_MODES (NATIVE_LEVEL_PC_TEXTURE_MODES * 2)
''',"GT3 format constant")

only(renderer,
'''validFaces += pc->faceType[blockIndex * 4 + face] < NATIVE_LEVEL_PC_TEXTURE_MODES;
''',
'''validFaces += pc->faceType[blockIndex * 4 + face] < NATIVE_LEVEL_PC_FACE_MODES;
''',"queue valid types")

only(renderer,
'''				const int mode=pc->faceType[quad*4+face];
				if (mode<0 || mode>=NATIVE_LEVEL_PC_TEXTURE_MODES) continue;
''',
'''				const int encoded=pc->faceType[quad*4+face];
				if (encoded>=NATIVE_LEVEL_PC_FACE_MODES) continue;
				const int mode=encoded % NATIVE_LEVEL_PC_TEXTURE_MODES;
				const int vertexCount=(encoded>=NATIVE_LEVEL_PC_TEXTURE_MODES)?3:6;
''',"multidraw face shape")

only(renderer,
'''				count[mode][at]=6;
''',
'''				count[mode][at]=vertexCount;
''',"multidraw counts")

# Traditional single-draw debug fallback uses different whitespace.
only(renderer,
'''				const int mode=pc->faceType[quad*4+face];
				if (mode>=NATIVE_LEVEL_PC_TEXTURE_MODES) continue;
				if (!NativeRenderer_LevelPCEnsureMaterialShader(mode)) continue;
''',
'''				const int encoded=pc->faceType[quad*4+face];
				if (encoded>=NATIVE_LEVEL_PC_FACE_MODES) continue;
				const int mode=encoded % NATIVE_LEVEL_PC_TEXTURE_MODES;
				const int vertexCount=(encoded>=NATIVE_LEVEL_PC_TEXTURE_MODES)?3:6;
				if (!NativeRenderer_LevelPCEnsureMaterialShader(mode)) continue;
''',"single draw GT3 metadata")

only(renderer,
'''				glDrawArrays(GL_TRIANGLES,
					quad*NATIVE_LEVEL_PC_VERTS_PER_BLOCK+face*6,6);
''',
'''				glDrawArrays(GL_TRIANGLES,
					quad*NATIVE_LEVEL_PC_VERTS_PER_BLOCK+face*6,vertexCount);
''',"single draw GT3 count")

for p in targets:
    raw=p.read_bytes()
    if raw!=original[p]:raise RuntimeError("Concurrent change detected: "+str(p))
    if normalized(p)==new[p]:raise RuntimeError("No changes: "+str(p))
    assert new[p].count('NATIVE_LEVEL_PC_FACE_MODES')>0 or p==main
backup.mkdir(parents=True,exist_ok=True)
for p in targets:
    dest=backup/(p.name+".before_"+hashlib.sha256(original[p]).hexdigest()[:12]+".bak")
    if not dest.exists():dest.write_bytes(original[p])
    print("BACKUP",dest)
for p in targets:
    newline="\r\n" if b"\r\n" in original[p] else "\n"
    p.write_bytes(new[p].replace("\n",newline).encode("utf-8"))
    print("PATCHED",p.name,"+bytes",len(new[p])-len(normalized(p)))
print("OPT-IN ONLY: installed ctr_native.exe unchanged")
