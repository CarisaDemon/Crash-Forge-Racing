"""GPU QA: compile exact retail face-selector topology + flip UV for dynamic/4x1.
Reproduces DrawLevelOvr1P_Select4x1ProjectedIndices + WriteProjectedUv statically.
Still experimental only; never changes retail/PS1 rendering."""
from pathlib import Path
import hashlib
r=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
p=r/'game'/'226'/'226_00_DrawLevelOvr1P.c'
backup=r/'backups'/'pc_gpu_retail_face_selectors_20261009'
backup.mkdir(parents=True,exist_ok=True)
raw=p.read_bytes()
bp=backup/'226_00_DrawLevelOvr1P.c.original'
if not bp.exists():bp.write_bytes(raw)
assert raw==bp.read_bytes(), 'File changed by another task; abort'
s=raw.decode('utf8').replace('\r\n','\n')
def replace(old,new):
    global s
    assert s.count(old)==1,(old[:80],s.count(old))
    s=s.replace(old,new,1)
replace('''            int lodFallback=0;
            FILE *lodFile=fopen''',
'''            int lodFallback=0;
            int selectorExact=0;
            int selectorFallback=0;
            int selectorUvFlipped=0;
            FILE *lodFile=fopen''')
replace('''                for (int face = 0; face < 4; ++face)
                {
                    const struct TextureLayout *tex =''',
'''                for (int face = 0; face < 4; ++face)
                {
                    /* Retail uses a selector table derived from the packed
                     * per-face rotation/mode, not fixed grid indices.
                     * Precompute this ONCE per mesh, not every camera frame.
                     * If its table index is outside the 24 known words or
                     * a byte does not map onto a projected record, preserve
                     * the legacy QA grid as a safe fallback.
                     */
                    const struct DrawLevelOvr1PFaceSelector *selector=
                        &sDrawLevelOvr1P4x1FaceSelectors[face];
                    const u32 patternIndex=
                        (mesh->ptrQuadBlockArray[qi].draw_order_low >>
                         selector->drawOrderShift)&0x1fu;
                    int faceVertexIndex[4];
                    int faceSelectorValid=patternIndex<OVR226_SCRATCH_INIT_WORD_COUNT;
                    int uvFlipped=0;
                    if (faceSelectorValid)
                    {
                        const u32 tableWord=R226.scratchInitTable[patternIndex];
                        uvFlipped=((s32)(tableWord<<8))<0;
                        for (int c=0;c<4;++c)
                        {
                            const u32 shift=(tableWord>>((3-c)*8))&0x1fu;
                            const u32 rawOffset=(selector->selector>>shift)&0xffu;
                            if (rawOffset%sizeof(struct DrawLevelOvr1PScratchVertex)!=0 ||
                                rawOffset/sizeof(struct DrawLevelOvr1PScratchVertex)>=9u)
                            {
                                faceSelectorValid=0;
                                break;
                            }
                            faceVertexIndex[c]=(int)(rawOffset/
                                sizeof(struct DrawLevelOvr1PScratchVertex));
                        }
                    }
                    if(faceSelectorValid)
                    {
                        ++selectorExact;
                        if(uvFlipped)++selectorUvFlipped;
                    }
                    else ++selectorFallback;
                    const struct TextureLayout *tex =''')
replace('''                        const int gridIndex = sDrawLevelOvr1PGridFaceIndices[face][corner];
                        const struct LevVertex *v = out[qi].v[gridIndex];''',
'''                        const int gridIndex = faceSelectorValid ?
                            faceVertexIndex[corner] : sDrawLevelOvr1PGridFaceIndices[face][corner];
                        const struct LevVertex *v = out[qi].v[gridIndex];''')
replace('''                            dst->u=(float)U[corner];
                            dst->v=(float)V[corner];''',
'''                            const int uvCorner=(faceSelectorValid && uvFlipped) ?
                                (corner^1) : corner;
                            dst->u=(float)U[uvCorner];
                            dst->v=(float)V[uvCorner];''')
replace('''            Platform_Log("[LEVEL PC GPU] texture LOD experiment=%d validated=%d fallback=%d\\n",
                previewTextureLod,lodAccepted,lodFallback);''',
'''            Platform_Log("[LEVEL PC GPU] texture LOD experiment=%d validated=%d fallback=%d\\n",
                previewTextureLod,lodAccepted,lodFallback);
            Platform_Log("[LEVEL PC GPU] retail selector faces exact=%d fallback=%d flippedUV=%d\\n",
                selectorExact,selectorFallback,selectorUvFlipped);''')
p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('RETAIL_FACE_SELECTOR_PRECOMPUTE_READY',p)
print('BEFORE_SHA256',hashlib.sha256(raw).hexdigest())
print('AFTER_SHA256',hashlib.sha256(p.read_bytes()).hexdigest())
print('SAFE: only experimental VBO uploaded when material preview enabled')
