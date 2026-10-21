from pathlib import Path
r=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
a=r/'platform'/'native_level_pc.c'
b=r/'platform'/'native_renderer.c'
backup=r/'backups'/'pc_gpu_viewport_depth_probe_20261009'
backup.mkdir(parents=True,exist_ok=True)
def load(p):
    raw=p.read_bytes()
    bk=backup/(p.name+'.before')
    if not bk.exists():bk.write_bytes(raw)
    assert bk.read_bytes()==raw
    return raw.decode('utf8').replace('\r\n','\n')
x=load(a)
old='''\t\t\tconst int w=originalViewport[2],h=originalViewport[3];
\t\t\tif (w>0 && h>0 && w<=2560 && h<=1600)'''
new='''\t\t\tconst int w=originalViewport[2],h=originalViewport[3];
\t\t\tstatic int loggedViewport;
\t\t\tif (!loggedViewport)
\t\t\t{
\t\t\t\tPlatform_Log("[LEVEL PC GPU] QA viewport x=%d y=%d w=%d h=%d pcW=%d pcH=%d fb=%d read=%d draw=%d glErr=0x%x\\\\n",
\t\t\t\t\toriginalViewport[0],originalViewport[1],w,h,
\t\t\t\t\tpc->viewportW,pc->viewportH,framebufferBefore,
\t\t\t\t\toldReadFbo,oldDrawFbo,(unsigned)glGetError());
\t\t\t\tloggedViewport=1;
\t\t\t}
\t\t\tif (w>0 && h>0 && w<=4096 && h<=2304)'''
assert x.count(old)==1
x=x.replace(old,new.replace('\\\\n','\\n'),1)
old='''\t\t\tif (w>0 && h>0 && w<=4096 && h<=2304)
\t\t\t{
\t\t\t\tif (!s_nativePCCompositeFbo)'''
new='''\t\t\tif (w>0 && h>0 && w<=4096 && h<=2304)
\t\t\t{
\t\t\t\tif (!s_nativePCCompositeFbo)'''
# guard logged above; no need replace old.
old='''\t\t\tglActiveTexture((GLenum)oldActiveTexture);
\t\t}
\t\tglGetIntegerv(GL_DEPTH_BITS,&availableDepth);'''
new='''\t\t\tglActiveTexture((GLenum)oldActiveTexture);
\t\t}
\t\tglGetIntegerv(GL_DEPTH_BITS,&availableDepth);'''
# add debug at log existing
old='''\t\t\tPlatform_Log("[LEVEL PC GPU] stress depth target framebuffer=%d depthBits=%d tempAttachment=%d\\n",
\t\t\t\t(int)framebufferBefore,(int)availableDepth,depthAttachmentAdded);'''
new='''\t\t\tPlatform_Log("[LEVEL PC GPU] stress depth target framebuffer=%d depthBits=%d tempAttachment=%d compositeFbo=%d err=0x%x\\n",
\t\t\t\t(int)framebufferBefore,(int)availableDepth,depthAttachmentAdded,compositeFboActive,(unsigned)glGetError());'''
assert x.count(old)==1
x=x.replace(old,new,1)
a.write_bytes(x.replace('\n','\r\n').encode('utf8'))
y=load(b)
old='''\t\tenabled=f!=NULL;
\t\tif(f) fclose(f);
\t\tchecked=1;
\t}
\tif (!enabled || written || !NativePerf_IsStressTestMeasuring())'''
new='''\t\tenabled=f!=NULL;
\t\tif(f) fclose(f);
\t\tchecked=1;
\t\tPlatform_Log("[LEVEL PC GPU] screenshot QA marker=%d presentViewport=%dx%d\\\\n",
\t\t\tenabled,s_presentViewport.w,s_presentViewport.h);
\t}
\tif (!enabled || written || !NativePerf_IsStressTestMeasuring())'''
assert y.count(old)==1
y=y.replace(old,new.replace('\\\\n','\\n'),1)
old='''\tif (w<8 || h<8 || w>2560 || h>1600) return;'''
new='''\tif (w<8 || h<8 || w>4096 || h>2304)
\t{
\t\tPlatform_Log("[LEVEL PC GPU] screenshot skipped invalid viewport %dx%d\\\\n",w,h);
\t\treturn;
\t}'''
assert y.count(old)==1
y=y.replace(old,new.replace('\\\\n','\\n'),1)
old='''\tGLint oldPack=4;
\tglGetIntegerv(GL_PACK_ALIGNMENT,&oldPack);
\tglPixelStorei(GL_PACK_ALIGNMENT,1);
\tglReadPixels(s_presentViewport.x,s_presentViewport.y,
\t\tw,h,GL_RGB,GL_UNSIGNED_BYTE,pixels);
\tGLenum err=glGetError();'''
new='''\tGLint oldPack=4;
\tglGetIntegerv(GL_PACK_ALIGNMENT,&oldPack);
\tGLenum stale=glGetError();
\tif (stale!=GL_NO_ERROR)
\t\tPlatform_Log("[LEVEL PC GPU] screenshot discarded previous GL error=0x%x\\\\n",(unsigned)stale);
\tglPixelStorei(GL_PACK_ALIGNMENT,1);
\tglReadPixels(s_presentViewport.x,s_presentViewport.y,
\t\tw,h,GL_RGB,GL_UNSIGNED_BYTE,pixels);
\tGLenum err=glGetError();'''
assert y.count(old)==1
y=y.replace(old,new.replace('\\\\n','\\n'),1)
b.write_bytes(y.replace('\n','\r\n').encode('utf8'))
print('VIEWPORT_AND_SCREENSHOT_PROBE_PATCHED')
