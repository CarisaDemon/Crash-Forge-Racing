from pathlib import Path
import hashlib
r=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
p=r/'platform'/'native_level_pc.c'
bk=r/'backups'/'pc_gpu_default_depth_direct_20261009'
bk.mkdir(parents=True,exist_ok=True)
oldBytes=p.read_bytes()
save=bk/'native_level_pc.c.before'
if not save.exists():save.write_bytes(oldBytes)
assert save.read_bytes()==oldBytes,'File changed by other task'
s=oldBytes.decode('utf8').replace('\r\n','\n')
def patch(a,b):
    global s
    assert s.count(a)==1,(a[:90],s.count(a))
    s=s.replace(a,b,1)
patch('''\t\tglGetIntegerv(GL_READ_FRAMEBUFFER_BINDING,&oldReadFbo);
\t\tglGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&oldDrawFbo);
\t\tif (framebufferBefore != 0)''',
'''\t\tglGetIntegerv(GL_READ_FRAMEBUFFER_BINDING,&oldReadFbo);
\t\tglGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&oldDrawFbo);
\t\tGLint defaultDepthBits=0,defaultDepthType=GL_NONE;
\t\tif(framebufferBefore==0)
\t\t{
\t\t\t/* In GL Core 3.3, GL_DEPTH_BITS queried via glGetIntegerv
\t\t\t * is removed and returned GL_INVALID_ENUM. Query the default
\t\t\t * framebuffer's GL_DEPTH attachment via the modern interface. */
\t\t\t(void)glGetError();
\t\t\tglGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_DEPTH,
\t\t\t\tGL_FRAMEBUFFER_ATTACHMENT_OBJECT_TYPE,&defaultDepthType);
\t\t\tGLenum queryError=glGetError();
\t\t\tif(queryError==GL_NO_ERROR && defaultDepthType!=GL_NONE)
\t\t\t{
\t\t\t\tglGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_DEPTH,
\t\t\t\t\tGL_FRAMEBUFFER_ATTACHMENT_DEPTH_SIZE,&defaultDepthBits);
\t\t\t\tqueryError=glGetError();
\t\t\t}
\t\t\tstatic int depthQueryLogged;
\t\t\tif(!depthQueryLogged)
\t\t\t{
\t\t\t\tPlatform_Log("[LEVEL PC GPU] default framebuffer depth type=0x%x bits=%d queryErr=0x%x\\\\n",
\t\t\t\t\t(unsigned)defaultDepthType,(int)defaultDepthBits,(unsigned)queryError);
\t\t\t\tdepthQueryLogged=1;
\t\t\t}
\t\t\tif(queryError!=GL_NO_ERROR) defaultDepthBits=0;
\t\t}
\t\tif (framebufferBefore != 0)''')
patch('''\t\tif (framebufferBefore==0)
\t\t{
\t\t\tGLint oldActiveTexture=0''',
'''\t\tif (framebufferBefore==0 && defaultDepthBits==0)
\t\t{
\t\t\tGLint oldActiveTexture=0''')
patch('''\t\tif (compositeFboActive || framebufferBefore!=0)
\t\t{
\t\t\tGLint objType=GL_NONE;
\t\t\tglGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,
\t\t\t\tGL_FRAMEBUFFER_ATTACHMENT_OBJECT_TYPE,&objType);
\t\t\tif (objType!=GL_NONE)
\t\t\t\tglGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,
\t\t\t\t\tGL_FRAMEBUFFER_ATTACHMENT_DEPTH_SIZE,&availableDepth);
\t\t}
\t\tstatic int once;''',
'''\t\tif (compositeFboActive || framebufferBefore!=0)
\t\t{
\t\t\tGLint objType=GL_NONE;
\t\t\tglGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,
\t\t\t\tGL_FRAMEBUFFER_ATTACHMENT_OBJECT_TYPE,&objType);
\t\t\tif (objType!=GL_NONE)
\t\t\t\tglGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,
\t\t\t\t\tGL_FRAMEBUFFER_ATTACHMENT_DEPTH_SIZE,&availableDepth);
\t\t}
\t\telse if(framebufferBefore==0)
\t\t\tavailableDepth=defaultDepthBits;
\t\tstatic int once;''')
p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('OPENGL_DEFAULT_DEPTH_DIRECT_QUERY_PATCHED',p)
print('BACKUP_SHA256',hashlib.sha256(oldBytes).hexdigest())
print('NEW_SHA256',hashlib.sha256(p.read_bytes()).hexdigest())
print('Only explicit stress-depth QA can use this path.')
