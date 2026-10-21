"""Opt-in strict native level material selection (retail fallback).
No game install changes; backup and atomic precheck before source edits.
"""
from pathlib import Path
import hashlib
r=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
path=r/"game"/"226"/"226_00_DrawLevelOvr1P.c"
raw=path.read_bytes()
newline="\r\n" if b"\r\n" in raw else "\n"
s=raw.decode("utf-8").replace("\r\n","\n")
old=s
def replace(old,new,label):
 global s
 n=s.count(old)
 if n!=1:raise RuntimeError("%s expected 1 match, got %d"%(label,n))
 s=s.replace(old,new,1)
replace(
'''            int staticCandidateBlocks=0;
            int previewTextureLod=0;
''',
'''            int staticCandidateBlocks=0;
            int staticRejectedStrictBlocks=0;
            int staticRejectedStrictBlendFaces=0;
            int staticRejectedStrictOrderFaces=0;
            int staticRejectedStrictUnsupportedFaces=0;
            int strictStatic=0;
            /* Opt-in defensive QA: the static cache is NOT allowed to
             * replace retail transparent materials and OT-order-biased faces.
             * Any unsafe face makes the entire quadblock fall back to PS1. */
            FILE *strictFlag=fopen("debug/level_pc_gpu_strict_material_stress.enable","rb");
            if (strictFlag)
            {
                strictStatic=1;
                fclose(strictFlag);
            }
            int previewTextureLod=0;
''', "strict counters and gate")
replace(
'''                ++staticCandidateBlocks;
                if (previewLowQuad)
''',
'''                ++staticCandidateBlocks;
                int strictBlockUnsafe=0;
                if (strictStatic)
                {
                    /* A textured level is opaque ONLY when both tpage blend
                     * bits are set (Turbocharged's 0x60 retail test). */
                    for (int f=0; f<4; ++f)
                    {
                        const struct TextureLayout *baseTexture =
                            DrawLevelOvr1P_ResolveTexturePointerChecked(
                                (uintptr_t)staticBlock->ptr_texture_mid[f]);
                        if (baseTexture==NULL || ((baseTexture->tpage >> 7) & 3u) >= 3u)
                        {
                            ++staticRejectedStrictUnsupportedFaces;
                            strictBlockUnsafe=1;
                        }
                        else if ((baseTexture->tpage & 0x60u) != 0x60u)
                        {
                            ++staticRejectedStrictBlendFaces;
                            strictBlockUnsafe=1;
                        }
                        /* Per-face signed draw order changes OT slot relative
                         * to camera depth. Static scene layer cannot yet
                         * reproduce that, so leave the entire block retail. */
                        const s8 order=(s8)(staticBlock->draw_order_high >> (f*8));
                        if (order!=0)
                        {
                            ++staticRejectedStrictOrderFaces;
                            strictBlockUnsafe=1;
                        }
                    }
                }
                if (strictBlockUnsafe)
                {
                    ++staticRejectedStrictBlocks;
                    continue;
                }
                if (previewLowQuad)
''',"strict whole-quad fallback")
replace(
'''            Platform_Log("[LEVEL PC GPU] static eligibility: candidates=%d water=%d animated=%d animatedTex=%d unresolved=%d total=%u GT3faces=%d\\n",
                staticCandidateBlocks,staticRejectedWater,
                staticRejectedAnimated,staticRejectedSelector,
                staticRejectedUnresolved,(unsigned)n,selectorSingleTriangles);
''',
'''            Platform_Log("[LEVEL PC GPU] static eligibility: candidates=%d water=%d animated=%d animatedTex=%d unresolved=%d total=%u GT3faces=%d\\n",
                staticCandidateBlocks,staticRejectedWater,
                staticRejectedAnimated,staticRejectedSelector,
                staticRejectedUnresolved,(unsigned)n,selectorSingleTriangles);
            if (strictStatic)
                Platform_Log("[LEVEL PC GPU] STRICT material policy: retained=%d rejectedBlocks=%d blendFaces=%d orderFaces=%d unsupportedFaces=%d (far LOD fallback recommended)\\n",
                    staticCandidateBlocks-staticRejectedStrictBlocks-staticRejectedUnresolved,
                    staticRejectedStrictBlocks,
                    staticRejectedStrictBlendFaces,
                    staticRejectedStrictOrderFaces,
                    staticRejectedStrictUnsupportedFaces);
''',"strict detailed logging")
if path.read_bytes()!=raw:raise RuntimeError("Concurrent source edits")
bk=r/"backups"/"turbo_native_strict_material_20261010"
bk.mkdir(parents=True,exist_ok=True)
dest=bk/(path.name+".before_"+hashlib.sha256(raw).hexdigest()[:12]+".bak")
if not dest.exists():dest.write_bytes(raw)
path.write_bytes(s.replace("\n",newline).encode("utf-8"))
print("BACKUP",dest)
print("PATCHED",path,"+",len(s)-len(old),"characters")
print("Default production/experimental settings unchanged unless strict debug marker exists")
