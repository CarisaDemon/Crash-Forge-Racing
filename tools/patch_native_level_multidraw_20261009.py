from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
src=root/'platform'/'native_level_pc.c'
bak=root/'backups'/'level_pc_multidraw_20261009'
bak.mkdir(parents=True,exist_ok=True)
raw=src.read_bytes(); back=bak/'native_level_pc.c.original'
if not back.exists():back.write_bytes(raw)
assert back.read_bytes()==raw,'Concurrent editor changed this file: abort'
s=raw.decode('utf8').replace('\r\n','\n')
old='''\tint lastMode=-1;
\tglGetIntegerv(GL_CURRENT_PROGRAM,&oldProgram);'''
new='''\tint lastMode=-1;
\tstatic int multiDrawChecked=0, multiDrawEnabled=1;
\tstatic u64 previewFrameCount, previewFaces, previewDriverDraws;
\tif (!multiDrawChecked)
\t{
\t\tFILE *disable=fopen("debug/level_pc_multidraw.disable","rb");
\t\tif (disable) { multiDrawEnabled=0; fclose(disable); }
\t\tmultiDrawChecked=1;
\t}
\tglGetIntegerv(GL_CURRENT_PROGRAM,&oldProgram);'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''\tfor(int i=0;i<pc->queueCount;++i)
\t{
\t\tconst int quad=pc->queued[i];
\t\tfor(int face=0;face<4;++face)
\t\t{
\t\t\tconst int mode=pc->faceType[quad*4+face];
\t\t\tif (mode>=NATIVE_LEVEL_PC_TEXTURE_MODES) continue;
\t\t\tif (!NativeRenderer_LevelPCEnsureMaterialShader(mode)) continue;
\t\t\tif(lastMode!=mode)
\t\t\t{
\t\t\t\tglUseProgram(pc->textureProgram[mode]);
\t\t\t\tglUniformMatrix3fv(pc->texViewMatrix[mode],1,GL_FALSE,pc->matrix);
\t\t\t\tglUniform3fv(pc->texViewTranslation[mode],1,pc->translation);
\t\t\t\tglUniform1f(pc->texScreen[mode],(float)pc->screen);
\t\t\t\tglUniform2f(pc->texViewport[mode],(float)pc->viewportW,(float)pc->viewportH);
\t\t\t\tglUniform1f(pc->texWide[mode],pc->wide?0.75f:1.0f);
\t\t\t\tlastMode=mode;
\t\t\t}
\t\t\tglDrawArrays(GL_TRIANGLES,
\t\t\t\tquad*NATIVE_LEVEL_PC_VERTS_PER_BLOCK+face*6,6);
\t\t}
\t}
'''
assert s.count(old)==1
new=r'''\tif (multiDrawEnabled)
\t{
\t\t/* The world mesh is persistent GL_STATIC_DRAW. Build only an
\t\t * O(visible blocks) index list; each shader/material format is one
\t\t * native OpenGL multi-draw instead of up to 256 driver draw calls.
\t\t * This QA overlay must not replace retail OT until transparency and
\t\t * front/back geometry are validated. */
\t\tGLint first[NATIVE_LEVEL_PC_TEXTURE_MODES][NATIVE_LEVEL_PC_MAX_QUEUED*4];
\t\tGLsizei count[NATIVE_LEVEL_PC_TEXTURE_MODES][NATIVE_LEVEL_PC_MAX_QUEUED*4];
\t\tint num[NATIVE_LEVEL_PC_TEXTURE_MODES]={0,0,0};
\t\tfor (int i=0;i<pc->queueCount;++i)
\t\t{
\t\t\tconst int quad=pc->queued[i];
\t\t\tfor (int face=0;face<4;++face)
\t\t\t{
\t\t\t\tconst int mode=pc->faceType[quad*4+face];
\t\t\t\tif (mode<0 || mode>=NATIVE_LEVEL_PC_TEXTURE_MODES) continue;
\t\t\t\tconst int at=num[mode]++;
\t\t\t\tfirst[mode][at]=quad*NATIVE_LEVEL_PC_VERTS_PER_BLOCK+face*6;
\t\t\t\tcount[mode][at]=6;
\t\t\t}
\t\t}
\t\tfor (int mode=0;mode<NATIVE_LEVEL_PC_TEXTURE_MODES;++mode)
\t\t{
\t\t\tif (!num[mode]) continue;
\t\t\tif (!NativeRenderer_LevelPCEnsureMaterialShader(mode)) continue;
\t\t\tglUseProgram(pc->textureProgram[mode]);
\t\t\tglUniformMatrix3fv(pc->texViewMatrix[mode],1,GL_FALSE,pc->matrix);
\t\t\tglUniform3fv(pc->texViewTranslation[mode],1,pc->translation);
\t\t\tglUniform1f(pc->texScreen[mode],(float)pc->screen);
\t\t\tglUniform2f(pc->texViewport[mode],(float)pc->viewportW,(float)pc->viewportH);
\t\t\tglUniform1f(pc->texWide[mode],pc->wide?0.75f:1.0f);
\t\t\tglMultiDrawArrays(GL_TRIANGLES,first[mode],count[mode],num[mode]);
\t\t\tpreviewDriverDraws++;
\t\t\tpreviewFaces+=(u64)num[mode];
\t\t}
\t}
\telse
\t{
\t\t/* Bit-for-bit legacy preview fallback for A/B validation. */
\t\tfor(int i=0;i<pc->queueCount;++i)
\t\t{
\t\t\tconst int quad=pc->queued[i];
\t\t\tfor(int face=0;face<4;++face)
\t\t\t{
\t\t\t\tconst int mode=pc->faceType[quad*4+face];
\t\t\t\tif (mode>=NATIVE_LEVEL_PC_TEXTURE_MODES) continue;
\t\t\t\tif (!NativeRenderer_LevelPCEnsureMaterialShader(mode)) continue;
\t\t\t\tif(lastMode!=mode)
\t\t\t\t{
\t\t\t\t\tglUseProgram(pc->textureProgram[mode]);
\t\t\t\t\tglUniformMatrix3fv(pc->texViewMatrix[mode],1,GL_FALSE,pc->matrix);
\t\t\t\t\tglUniform3fv(pc->texViewTranslation[mode],1,pc->translation);
\t\t\t\t\tglUniform1f(pc->texScreen[mode],(float)pc->screen);
\t\t\t\t\tglUniform2f(pc->texViewport[mode],(float)pc->viewportW,(float)pc->viewportH);
\t\t\t\t\tglUniform1f(pc->texWide[mode],pc->wide?0.75f:1.0f);
\t\t\t\t\tlastMode=mode;
\t\t\t\t}
\t\t\t\tglDrawArrays(GL_TRIANGLES,
\t\t\t\t\tquad*NATIVE_LEVEL_PC_VERTS_PER_BLOCK+face*6,6);
\t\t\t\tpreviewDriverDraws++;
\t\t\t\tpreviewFaces++;
\t\t\t}
\t\t}
\t}
\tpreviewFrameCount++;
\tif ((previewFrameCount%300u)==0)
\t{
\t\tPlatform_Log("[LEVEL PC GPU] preview path=%s frames=300 faces=%llu drawcalls=%llu mesh=%d blocks\\n",
\t\t\tmultiDrawEnabled?"multidraw":"legacy",
\t\t\t(unsigned long long)previewFaces,
\t\t\t(unsigned long long)previewDriverDraws,pc->queueCount);
\t\tpreviewFaces=0;
\t\tpreviewDriverDraws=0;
\t}
'''.replace('\\t','\t')
s=s.replace(old,new,1)
src.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('WRITTEN',src)
print('BACKUP',back,'sha256',hashlib.sha256(raw).hexdigest())
print('NEW_HASH',hashlib.sha256(src.read_bytes()).hexdigest())
print('PC_BATCHING opt-in material preview, multi-draw default only in opt-in')
