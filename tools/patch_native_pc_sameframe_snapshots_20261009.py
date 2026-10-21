from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
path=root/'platform'/'native_renderer.c'
backup=root/'backups'/'native_level_gpu_snapshot_20261009'
backup.mkdir(exist_ok=True,parents=True)
raw=path.read_bytes()
b=backup/'native_renderer.c.original'
if not b.exists():b.write_bytes(raw)
assert raw==b.read_bytes(),'Other chat changed renderer'
s=raw.decode('utf-8').replace('\r\n','\n')
anchor='''void NativeRenderer_EndScene(void)
{
\t/* Explicit opt-in preview overlays only a handful of compiled blocks'''
assert s.count(anchor)==1
replacement=r'''#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
/* Same-frame PC-level visual QA. Capture only the game's own OpenGL
 * viewport, never the desktop or other applications, and never touch
 * keyboard/mouse. This opt-in readback is intentionally excluded from
 * normal gameplay and creates exactly two PPM files per process. */
static void NativeRenderer_CaptureGameViewportPPM(const char *path)
{
	const int w=s_presentViewport.w, h=s_presentViewport.h;
	if (w<8 || h<8 || w>2560 || h>1600) return;
	const size_t stride=(size_t)w*3u;
	u8 *pixels=(u8 *)malloc(stride*(size_t)h);
	if (!pixels) return;
	GLint oldPack=4;
	glGetIntegerv(GL_PACK_ALIGNMENT,&oldPack);
	glPixelStorei(GL_PACK_ALIGNMENT,1);
	glReadPixels(s_presentViewport.x,s_presentViewport.y,
		w,h,GL_RGB,GL_UNSIGNED_BYTE,pixels);
	GLenum err=glGetError();
	glPixelStorei(GL_PACK_ALIGNMENT,oldPack);
	if (err == GL_NO_ERROR)
	{
		FILE *f=fopen(path,"wb");
		if (f)
		{
			fprintf(f,"P6\\n%d %d\\n255\\n",w,h);
			for (int y=h-1;y>=0;--y)
				fwrite(pixels+(size_t)y*stride,1,stride,f);
			fclose(f);
			Platform_Log("[LEVEL PC GPU] same-frame game-only screenshot %s (%dx%d)\\n",path,w,h);
		}
	}
	else
		Platform_LogError("[LEVEL PC GPU] game framebuffer read failed (GL=%u)\\n",(unsigned)err);
	free(pixels);
}

static int NativeRenderer_LevelPCShouldCaptureSnapshot(void)
{
	static int checked=0,enabled=0,written=0,seen=0;
	if (!checked)
	{
		FILE *f=fopen("debug/level_pc_snapshot.enable","rb");
		enabled=f!=NULL;
		if(f) fclose(f);
		checked=1;
	}
	if (!enabled || written || !NativePerf_IsStressTestMeasuring())
		return 0;
	if (++seen < 240) return 0;
	written=1;
	return 1;
}
#endif

void NativeRenderer_EndScene(void)
{
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
	const int pcSnapshot=NativeRenderer_LevelPCShouldCaptureSnapshot();
	if (pcSnapshot)
		NativeRenderer_CaptureGameViewportPPM("debug/level_pc_snapshot_before.ppm");
#endif
	/* Explicit opt-in preview overlays only a handful of compiled blocks'''.replace('\\t','\t')
s=s.replace(anchor,replacement,1)
anchor='''\tNativeRenderer_LevelPCDrawQueued();
\ts_framebufferNeedsUpdate = 1;'''
replace='''\tNativeRenderer_LevelPCDrawQueued();
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
\tif (pcSnapshot)
\t\tNativeRenderer_CaptureGameViewportPPM("debug/level_pc_snapshot_after.ppm");
#endif
\ts_framebufferNeedsUpdate = 1;'''
assert s.count(anchor)==1
s=s.replace(anchor,replace,1)
path.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('GAME_ONLY_CAPTURE_PATCHED',path)
print('OLD_SHA',hashlib.sha256(raw).hexdigest())
print('NEW_SHA',hashlib.sha256(path.read_bytes()).hexdigest())
print('MARKER=debug/level_pc_snapshot.enable, only during stress')
