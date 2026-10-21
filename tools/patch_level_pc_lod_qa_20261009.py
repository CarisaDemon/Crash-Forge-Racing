from pathlib import Path
import hashlib
r=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
paths=[r/'platform'/'native_level_pc.c',r/'game'/'226'/'226_00_DrawLevelOvr1P.c']
bak=r/'backups'/'level_pc_lod_qa_20261009'
bak.mkdir(parents=True,exist_ok=True)
s={}
for p in paths:
    b=p.read_bytes()
    dest=bak/(p.name+'.before')
    if not dest.exists():dest.write_bytes(b)
    assert dest.read_bytes()==b,'Concurrent source edit'
    s[p]=b.decode('utf8').replace('\r\n','\n')
native,level=paths
old='#define NATIVE_LEVEL_PC_MAX_QUEUED (64)'
assert s[native].count(old)==1
s[native]=s[native].replace(old,'#define NATIVE_LEVEL_PC_MAX_QUEUED (512) /* GPU-only preview: more BSP-visible blocks */')
old='''        if (gpuVertices != NULL && gpuFaceTypes != NULL)
        {
            for (size_t qi = 0; qi < n; ++qi)'''
new='''        if (gpuVertices != NULL && gpuFaceTypes != NULL)
        {
            int previewTextureLod=0;
            int lodAccepted=0;
            int lodFallback=0;
            FILE *lodFile=fopen("debug/level_pc_texture_lod_index.txt","rb");
            if (lodFile!=NULL)
            {
                int readIndex=0;
                if (fscanf(lodFile,"%d",&readIndex)==1 &&
                    readIndex>=0 && readIndex<=3)
                    previewTextureLod=readIndex;
                fclose(lodFile);
            }
            for (size_t qi = 0; qi < n; ++qi)'''
assert s[level].count(old)==1
s[level]=s[level].replace(old,new,1)
old='''                    int format=tex?((tex->tpage>>7)&3):3;
                    if(format<3) gpuFaceTypes[qi*4u+(size_t)face]=(u8)format;'''
new='''                    if(tex && previewTextureLod)
                    {
                        /* PS1 quadblock mid textures are sequential layouts
                         * for distance-based LOD (+1/+2/+3). Choose an
                         * explicit source for controlled native GPU QA.
                         * This does not alter retail texture choice. */
                        const struct TextureLayout *candidate =
                            DrawLevelOvr1P_ResolveTexturePointerChecked(
                                (uintptr_t)(tex+previewTextureLod));
                        if(candidate)
                        {
                            tex=candidate;
                            ++lodAccepted;
                        }
                        else ++lodFallback;
                    }
                    int format=tex?((tex->tpage>>7)&3):3;
                    if(format<3) gpuFaceTypes[qi*4u+(size_t)face]=(u8)format;'''
assert s[level].count(old)==1
s[level]=s[level].replace(old,new,1)
old='''            NativeRenderer_LevelPCUpload(mesh->ptrQuadBlockArray, gpuVertices, gpuFaceTypes,
                (int)(n * 24u), (int)n);'''
new='''            NativeRenderer_LevelPCUpload(mesh->ptrQuadBlockArray, gpuVertices, gpuFaceTypes,
                (int)(n * 24u), (int)n);
            Platform_Log("[LEVEL PC GPU] texture LOD experiment=%d validated=%d fallback=%d\\\\n",
                previewTextureLod,lodAccepted,lodFallback);'''.replace('\\\\n','\\n')
assert s[level].count(old)==1
s[level]=s[level].replace(old,new,1)
for p in paths:
    p.write_bytes(s[p].replace('\n','\r\n').encode('utf8'))
    print('UPDATED',p,'SHA',hashlib.sha256(p.read_bytes()).hexdigest())
print('DEBUG_OPT_IN_LOD_FILE=debug/level_pc_texture_lod_index.txt')
