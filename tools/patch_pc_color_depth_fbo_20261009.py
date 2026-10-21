from pathlib import Path
import hashlib
r=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
p=r/'platform'/'native_level_pc.c'
b=r/'backups'/'pc_gpu_color_depth_fbo_20261009'
b.mkdir(parents=True,exist_ok=True)
original=p.read_bytes()
bp=b/'native_level_pc.c.before'
if not bp.exists():bp.write_bytes(original)
assert bp.read_bytes()==original,'Source modified concurrently; abort'
s=original.decode('utf8').replace('\r\n','\n')
def patch(a,b):
  global s
  count=s.count(a)
  assert count==1,(count,a[:100])
  s=s.replace(a,b,1)
patch('''static GLuint s_nativePCDepthRbo;
static int s_nativePCDepthRboWidth, s_nativePCDepthRboHeight;''',
'''static GLuint s_nativePCDepthRbo;
static int s_nativePCDepthRboWidth, s_nativePCDepthRboHeight;
static GLuint s_nativePCCompositeFbo, s_nativePCCompositeTex;
static int s_nativePCCompositeWidth, s_nativePCCompositeHeight;''')
patch('''\tif (s_nativePCDepthRbo != 0)
\t\tglDeleteRenderbuffers(1, &s_nativePCDepthRbo);''',
'''\tif (s_nativePCCompositeFbo != 0)
\t\tglDeleteFramebuffers(1, &s_nativePCCompositeFbo);
\tif (s_nativePCCompositeTex != 0)
\t\tglDeleteTextures(1, &s_nativePCCompositeTex);
\ts_nativePCCompositeFbo=s_nativePCCompositeTex=0;
\ts_nativePCCompositeWidth=s_nativePCCompositeHeight=0;
\tif (s_nativePCDepthRbo != 0)
\t\tglDeleteRenderbuffers(1, &s_nativePCDepthRbo);''')
patch('''\tGLint framebufferBefore=0, originalDepthAttachment=GL_NONE;
\tGLboolean wasCull=glIsEnabled(GL_CULL_FACE);''',
'''\tGLint framebufferBefore=0, originalDepthAttachment=GL_NONE;
\tGLint oldReadFbo=0,oldDrawFbo=0;
\tGLint originalViewport[4]={0,0,0,0};
\tint compositeFboActive=0;
\tGLboolean wasCull=glIsEnabled(GL_CULL_FACE);''')
patch('''\t\tglGetIntegerv(GL_FRAMEBUFFER_BINDING,&framebufferBefore);
\t\tif (framebufferBefore != 0)''',
'''\t\tglGetIntegerv(GL_FRAMEBUFFER_BINDING,&framebufferBefore);
\t\tglGetIntegerv(GL_READ_FRAMEBUFFER_BINDING,&oldReadFbo);
\t\tglGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&oldDrawFbo);
\t\tif (framebufferBefore != 0)''')
# Insert branch for FB0 before querying depth bits. Maintain prior path if FBO !=0.
needle='''\t\tglGetIntegerv(GL_DEPTH_BITS,&availableDepth);
\t\tstatic int once;'''
replacement='''\t\t/* Windows SDL default framebuffer reports GL_DEPTH_BITS=0 on
\t\t * this RX570, despite SDL requesting a 24-bit depth pixel format.
\t\t * Only for the explicit stress QA mode, copy the current game
\t\t * backbuffer into a full-color/depth FBO, render native world
\t\t * geometry there, then blit the result back. PS1 paths never use
\t\t * this FBO, and regular gameplay is completely unchanged. */
\t\tif (framebufferBefore==0)
\t\t{
\t\t\tGLint oldActiveTexture=0,oldBoundTexture=0,oldRenderbuffer=0;
\t\t\tglGetIntegerv(GL_VIEWPORT,originalViewport);
\t\t\tglGetIntegerv(GL_ACTIVE_TEXTURE,&oldActiveTexture);
\t\t\tglGetIntegerv(GL_TEXTURE_BINDING_2D,&oldBoundTexture);
\t\t\tglGetIntegerv(GL_RENDERBUFFER_BINDING,&oldRenderbuffer);
\t\t\tconst int w=originalViewport[2],h=originalViewport[3];
\t\t\tif (w>0 && h>0 && w<=2560 && h<=1600)
\t\t\t{
\t\t\t\tif (!s_nativePCCompositeFbo)
\t\t\t\t\tglGenFramebuffers(1,&s_nativePCCompositeFbo);
\t\t\t\tif (!s_nativePCCompositeTex)
\t\t\t\t\tglGenTextures(1,&s_nativePCCompositeTex);
\t\t\t\tif (!s_nativePCDepthRbo)
\t\t\t\t\tglGenRenderbuffers(1,&s_nativePCDepthRbo);
\t\t\t\tif (s_nativePCCompositeFbo && s_nativePCCompositeTex && s_nativePCDepthRbo)
\t\t\t\t{
\t\t\t\t\tglBindTexture(GL_TEXTURE_2D,s_nativePCCompositeTex);
\t\t\t\t\tglTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
\t\t\t\t\tglTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
\t\t\t\t\tglBindRenderbuffer(GL_RENDERBUFFER,s_nativePCDepthRbo);
\t\t\t\t\tif (w!=s_nativePCCompositeWidth || h!=s_nativePCCompositeHeight)
\t\t\t\t\t{
\t\t\t\t\t\tglTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,w,h,0,GL_RGBA,GL_UNSIGNED_BYTE,NULL);
\t\t\t\t\t\tglRenderbufferStorage(GL_RENDERBUFFER,GL_DEPTH_COMPONENT24,w,h);
\t\t\t\t\t\ts_nativePCCompositeWidth=w;s_nativePCCompositeHeight=h;
\t\t\t\t\t\ts_nativePCDepthRboWidth=w;s_nativePCDepthRboHeight=h;
\t\t\t\t\t}
\t\t\t\t\tglBindFramebuffer(GL_FRAMEBUFFER,s_nativePCCompositeFbo);
\t\t\t\t\tglFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,
\t\t\t\t\t\tGL_TEXTURE_2D,s_nativePCCompositeTex,0);
\t\t\t\t\tglFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,
\t\t\t\t\t\tGL_RENDERBUFFER,s_nativePCDepthRbo);
\t\t\t\t\tconst GLenum status=glCheckFramebufferStatus(GL_FRAMEBUFFER);
\t\t\t\t\tif (status==GL_FRAMEBUFFER_COMPLETE)
\t\t\t\t\t{
\t\t\t\t\t\tglDisable(GL_SCISSOR_TEST);
\t\t\t\t\t\tglBindFramebuffer(GL_READ_FRAMEBUFFER,(GLuint)oldReadFbo);
\t\t\t\t\t\tglBindFramebuffer(GL_DRAW_FRAMEBUFFER,s_nativePCCompositeFbo);
\t\t\t\t\t\tglBlitFramebuffer(originalViewport[0],originalViewport[1],
\t\t\t\t\t\t\toriginalViewport[0]+w,originalViewport[1]+h,
\t\t\t\t\t\t\t0,0,w,h,GL_COLOR_BUFFER_BIT,GL_NEAREST);
\t\t\t\t\t\tglBindFramebuffer(GL_FRAMEBUFFER,s_nativePCCompositeFbo);
\t\t\t\t\t\tglViewport(0,0,w,h);
\t\t\t\t\t\tif (wasScissor)glEnable(GL_SCISSOR_TEST);
\t\t\t\t\t\tcompositeFboActive=1;
\t\t\t\t\t}
\t\t\t\t\telse
\t\t\t\t\t{
\t\t\t\t\t\tstatic int onceError;
\t\t\t\t\t\tif(!onceError){Platform_LogError("[LEVEL PC GPU] temporary FBO incomplete=0x%x\\\\n",(unsigned)status);onceError=1;}
\t\t\t\t\t\tglBindFramebuffer(GL_READ_FRAMEBUFFER,(GLuint)oldReadFbo);
\t\t\t\t\t\tglBindFramebuffer(GL_DRAW_FRAMEBUFFER,(GLuint)oldDrawFbo);
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t\tglBindTexture(GL_TEXTURE_2D,(GLuint)oldBoundTexture);
\t\t\tglBindRenderbuffer(GL_RENDERBUFFER,(GLuint)oldRenderbuffer);
\t\t\tglActiveTexture((GLenum)oldActiveTexture);
\t\t}
\t\tglGetIntegerv(GL_DEPTH_BITS,&availableDepth);
\t\tstatic int once;'''
assert s.count(needle)==1
s=s.replace(needle,replacement.replace('\\\\n','\\n'),1)
# insert FBO reverse transfer and restore in render cleanup, after gl depth restore but before restore other states.
needle='''\tif(wasCull)glEnable(GL_CULL_FACE);else glDisable(GL_CULL_FACE);
\tif(wasScissor)glEnable(GL_SCISSOR_TEST);else glDisable(GL_SCISSOR_TEST);
\tglBindVertexArray((GLuint)oldVao);'''
replacement='''\tif (compositeFboActive)
\t{
\t\tconst int w=originalViewport[2],h=originalViewport[3];
\t\tglDisable(GL_SCISSOR_TEST);
\t\tglBindFramebuffer(GL_READ_FRAMEBUFFER,s_nativePCCompositeFbo);
\t\tglBindFramebuffer(GL_DRAW_FRAMEBUFFER,(GLuint)oldDrawFbo);
\t\tglBlitFramebuffer(0,0,w,h,
\t\t\toriginalViewport[0],originalViewport[1],
\t\t\toriginalViewport[0]+w,originalViewport[1]+h,
\t\t\tGL_COLOR_BUFFER_BIT,GL_NEAREST);
\t\tglBindFramebuffer(GL_READ_FRAMEBUFFER,(GLuint)oldReadFbo);
\t\tglBindFramebuffer(GL_DRAW_FRAMEBUFFER,(GLuint)oldDrawFbo);
\t\tglViewport(originalViewport[0],originalViewport[1],w,h);
\t}
\tif(wasCull)glEnable(GL_CULL_FACE);else glDisable(GL_CULL_FACE);
\tif(wasScissor)glEnable(GL_SCISSOR_TEST);else glDisable(GL_SCISSOR_TEST);
\tglBindVertexArray((GLuint)oldVao);'''
assert s.count(needle)==1
s=s.replace(needle,replacement,1)
p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('EXPERIMENTAL_DEPTH_COLOR_FBO_PATCHED',p,'SHA256',hashlib.sha256(p.read_bytes()).hexdigest())
print('BACKUP',bp)
print('NEVER_USED_WITHOUT_DEPTH_STRESS_MARKER_AND_MEASUREMENT')
