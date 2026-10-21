from pathlib import Path
import hashlib
r=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
p=r/'platform'/'native_level_pc.c'
bk=r/'backups'/'pc_gpu_core_depth_query_fix_20261009'
bk.mkdir(parents=True,exist_ok=True)
raw=p.read_bytes()
save=bk/'native_level_pc.c.before'
if not save.exists():save.write_bytes(raw)
assert save.read_bytes()==raw,'Unexpected external edit'
txt=raw.decode('utf8').replace('\r\n','\n')
old='''\t\tglGetIntegerv(GL_DEPTH_BITS,&availableDepth);
\t\tstatic int once;'''
new='''\t\t/* GL_DEPTH_BITS (0x0D56) is removed from modern Core profiles:
\t\t * glGetIntegerv(GL_DEPTH_BITS) generated GL_INVALID_ENUM on RX570,
\t\t * masked the valid 24-bit native renderbuffer, and contaminated
\t\t * subsequent screenshot glGetError state. Query the FBO attachment
\t\t * directly, the supported GL 3.x Core form. */
\t\tif (compositeFboActive || framebufferBefore!=0)
\t\t{
\t\t\tGLint objType=GL_NONE;
\t\t\tglGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,
\t\t\t\tGL_FRAMEBUFFER_ATTACHMENT_OBJECT_TYPE,&objType);
\t\t\tif (objType!=GL_NONE)
\t\t\t\tglGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,
\t\t\t\t\tGL_FRAMEBUFFER_ATTACHMENT_DEPTH_SIZE,&availableDepth);
\t\t}
\t\tstatic int once;'''
assert txt.count(old)==1
txt=txt.replace(old,new,1)
p.write_bytes(txt.replace('\n','\r\n').encode('utf8'))
print('FIXED_GL3_CORE_DEPTH_SIZE_QUERY',p)
print('BEFORE_SHA256',hashlib.sha256(raw).hexdigest())
print('AFTER_SHA256',hashlib.sha256(p.read_bytes()).hexdigest())
