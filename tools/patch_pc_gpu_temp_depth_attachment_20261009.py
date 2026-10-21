"""Temporary depth attachment for native GPU overlay QA.
Retains old PS1 framebuffer behavior; only explicit stress/depth marker
can attach, and attachment is detached before returning to retail draw code.
"""
from pathlib import Path
import hashlib
r=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
p=r/'platform'/'native_level_pc.c'
bak=r/'backups'/'pc_gpu_temporary_depth_attachment_20261009'
bak.mkdir(parents=True,exist_ok=True)
orig=p.read_bytes();b=bak/'native_level_pc.c.original'
if not b.exists():b.write_bytes(orig)
assert b.read_bytes()==orig,'File changed externally; avoid overwrite'
s=orig.decode('utf8').replace('\r\n','\n')
def change(old,new):
    global s
    assert s.count(old)==1,(old[:90],s.count(old))
    s=s.replace(old,new,1)
change('''static struct NativeLevelPCMesh s_nativeLevelPC;''',
'''static struct NativeLevelPCMesh s_nativeLevelPC;
static GLuint s_nativePCDepthRbo;
static int s_nativePCDepthRboWidth, s_nativePCDepthRboHeight;''')
change('''void NativeRenderer_LevelPCReset(void)
{
\tif (s_nativeLevelPC.vbo != 0)''',
'''void NativeRenderer_LevelPCReset(void)
{
\tif (s_nativePCDepthRbo != 0)
\t\tglDeleteRenderbuffers(1, &s_nativePCDepthRbo);
\ts_nativePCDepthRbo=0;
\ts_nativePCDepthRboWidth=s_nativePCDepthRboHeight=0;
\tif (s_nativeLevelPC.vbo != 0)''')
change('''\tconst int nativeDepthQA=NativeRenderer_LevelPCStressDepthQA();
\tGLboolean wasCull=glIsEnabled(GL_CULL_FACE);''',
'''\tconst int nativeDepthQA=NativeRenderer_LevelPCStressDepthQA();
\tint depthAttachmentAdded=0;
\tGLint framebufferBefore=0, originalDepthAttachment=GL_NONE;
\tGLboolean wasCull=glIsEnabled(GL_CULL_FACE);''')
change('''\t\tglGetFloatv(GL_DEPTH_CLEAR_VALUE,&oldDepthClear);
\t\tglGetIntegerv(GL_DEPTH_BITS,&availableDepth);
\t}
\tglActiveTexture(GL_TEXTURE0);''',
'''\t\tglGetFloatv(GL_DEPTH_CLEAR_VALUE,&oldDepthClear);
\t\tglGetIntegerv(GL_FRAMEBUFFER_BINDING,&framebufferBefore);
\t\tif (framebufferBefore != 0)
\t\t{
\t\t\tglGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,
\t\t\t\tGL_FRAMEBUFFER_ATTACHMENT_OBJECT_TYPE,&originalDepthAttachment);
\t\t\tif (originalDepthAttachment == GL_NONE)
\t\t\t{
\t\t\t\tGLint viewport[4],oldRenderbuffer=0;
\t\t\t\tglGetIntegerv(GL_VIEWPORT,viewport);
\t\t\t\tglGetIntegerv(GL_RENDERBUFFER_BINDING,&oldRenderbuffer);
\t\t\t\tif (viewport[2]>0 && viewport[3]>0 &&
\t\t\t\t    viewport[2]<=4096 && viewport[3]<=4096)
\t\t\t\t{
\t\t\t\t\tif (!s_nativePCDepthRbo)
\t\t\t\t\t\tglGenRenderbuffers(1,&s_nativePCDepthRbo);
\t\t\t\t\tif (s_nativePCDepthRbo)
\t\t\t\t\t{
\t\t\t\t\t\tglBindRenderbuffer(GL_RENDERBUFFER,s_nativePCDepthRbo);
\t\t\t\t\t\tif (s_nativePCDepthRboWidth != viewport[2] ||
\t\t\t\t\t\t    s_nativePCDepthRboHeight != viewport[3])
\t\t\t\t\t\t{
\t\t\t\t\t\t\tglRenderbufferStorage(GL_RENDERBUFFER,GL_DEPTH_COMPONENT24,
\t\t\t\t\t\t\t\tviewport[2],viewport[3]);
\t\t\t\t\t\t\ts_nativePCDepthRboWidth=viewport[2];
\t\t\t\t\t\t\ts_nativePCDepthRboHeight=viewport[3];
\t\t\t\t\t\t}
\t\t\t\t\t\tglFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,
\t\t\t\t\t\t\tGL_RENDERBUFFER,s_nativePCDepthRbo);
\t\t\t\t\t\tdepthAttachmentAdded=1;
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\tglBindRenderbuffer(GL_RENDERBUFFER,(GLuint)oldRenderbuffer);
\t\t\t}
\t\t}
\t\tglGetIntegerv(GL_DEPTH_BITS,&availableDepth);
\t\tstatic int once;
\t\tif (!once)
\t\t{
\t\t\tPlatform_Log("[LEVEL PC GPU] stress depth target framebuffer=%d depthBits=%d tempAttachment=%d\\n",
\t\t\t\t(int)framebufferBefore,(int)availableDepth,depthAttachmentAdded);
\t\t\tonce=1;
\t\t}
\t}
\tglActiveTexture(GL_TEXTURE0);''')
change('''\tif(nativeDepthQA)
\t{
\t\tglDepthMask(oldDepthMask);
\t\tglDepthFunc((GLenum)oldDepthFunc);
\t\tglClearDepth((GLdouble)oldDepthClear);
\t}
\tif(wasCull)glEnable(GL_CULL_FACE);else glDisable(GL_CULL_FACE);''',
'''\tif(nativeDepthQA)
\t{
\t\tglDepthMask(oldDepthMask);
\t\tglDepthFunc((GLenum)oldDepthFunc);
\t\tglClearDepth((GLdouble)oldDepthClear);
\t\tif(depthAttachmentAdded)
\t\t{
\t\t\t/* The PS1 framebuffer explicitly has no depth attachment.
\t\t\t * Remove the temporary RBO before returning to its owner. */
\t\t\tglFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,
\t\t\t\tGL_RENDERBUFFER,0);
\t\t}
\t}
\tif(wasCull)glEnable(GL_CULL_FACE);else glDisable(GL_CULL_FACE);''')
p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('TEMPORARY_GL_DEPTH_ATTACHED_FOR_QA',p)
print('ORIG_SHA',hashlib.sha256(orig).hexdigest())
print('NEW_SHA',hashlib.sha256(p.read_bytes()).hexdigest())
print('DEPTH_ATTACH_ROLLBACK_ENFORCED, only during stress if marker exists')
