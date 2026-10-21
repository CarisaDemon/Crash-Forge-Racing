from pathlib import Path
import hashlib
r=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
p=r/'platform'/'native_level_pc.c'
b=r/'backups'/'pc_gpu_depth_qa_20261009'
b.mkdir(parents=True,exist_ok=True)
raw=p.read_bytes()
backup=b/'native_level_pc.c.before'
if not backup.exists():backup.write_bytes(raw)
assert raw==backup.read_bytes(),'Source changed during edit'
s=raw.decode('utf8').replace('\r\n','\n')
def sub(old,new):
    global s
    assert s.count(old)==1,(s.count(old),old[:100])
    s=s.replace(old,new,1)
old='''static void NativeRenderer_LevelPCDrawTextured(void)
{'''
new='''/* Explicitly experimental native track depth-buffer validation.
 * Never enabled for the default retail renderer, and never for normal play.
 * This test clears depth ONLY after the PS1 framebuffer has been submitted,
 * so that resident GPU track faces can depth-test against one another. It
 * does not solve ordering/occlusion of existing PS1 sprites or objects.
 */
static int NativeRenderer_LevelPCStressDepthQA(void)
{
	static int checked, enabled;
	if (!checked)
	{
		FILE *f=fopen("debug/level_pc_gpu_depth_stress.enable","rb");
		enabled=(f!=NULL);
		if (f)fclose(f);
		checked=1;
	}
	return enabled && NativePerf_IsStressTestMeasuring();
}

static void NativeRenderer_LevelPCDrawTextured(void)
{'''
sub(old,new)
sub('''\tGLboolean wasDepth=glIsEnabled(GL_DEPTH_TEST);
\tGLboolean wasCull=glIsEnabled(GL_CULL_FACE);''',
'''\tGLboolean wasDepth=glIsEnabled(GL_DEPTH_TEST);
\tGLboolean oldDepthMask=GL_TRUE;
\tGLint oldDepthFunc=GL_LESS, availableDepth=0;
\tGLfloat oldDepthClear=1.0f;
\tconst int nativeDepthQA=NativeRenderer_LevelPCStressDepthQA();
\tGLboolean wasCull=glIsEnabled(GL_CULL_FACE);''')
sub('''\tglGetFloatv(GL_BLEND_COLOR,oldBlendColor);
\tglActiveTexture(GL_TEXTURE0);''',
'''\tglGetFloatv(GL_BLEND_COLOR,oldBlendColor);
\tif (nativeDepthQA)
\t{
\t\tglGetBooleanv(GL_DEPTH_WRITEMASK,&oldDepthMask);
\t\tglGetIntegerv(GL_DEPTH_FUNC,&oldDepthFunc);
\t\tglGetFloatv(GL_DEPTH_CLEAR_VALUE,&oldDepthClear);
\t\tglGetIntegerv(GL_DEPTH_BITS,&availableDepth);
\t}
\tglActiveTexture(GL_TEXTURE0);''')
sub('''\tglDisable(GL_DEPTH_TEST);
\tglDisable(GL_CULL_FACE);
\tglDisable(GL_SCISSOR_TEST);
\tglEnable(GL_BLEND);
\tglBlendEquationSeparate(GL_FUNC_ADD,GL_FUNC_ADD);
\tglBlendColor(0.0f,0.0f,0.0f,0.50f);
\tglBlendFuncSeparate(GL_CONSTANT_ALPHA,GL_ONE_MINUS_CONSTANT_ALPHA,GL_ONE,GL_ZERO);
''',
'''\tglDisable(GL_DEPTH_TEST);
\tglDisable(GL_CULL_FACE);
\tglDisable(GL_SCISSOR_TEST);
\tglEnable(GL_BLEND);
\tglBlendEquationSeparate(GL_FUNC_ADD,GL_FUNC_ADD);
\tif (nativeDepthQA && availableDepth > 0)
\t{
\t\tstatic int logOnce;
\t\tif (!logOnce)
\t\t{
\t\t\tPlatform_Log("[LEVEL PC GPU] test-only depth buffer enabled bits=%d (sprite/OT ordering not solved)\\n",availableDepth);
\t\t\tlogOnce=1;
\t\t}
\t\tglClearDepth(1.0);
\t\tglDepthMask(GL_TRUE);
\t\tglClear(GL_DEPTH_BUFFER_BIT);
\t\tglEnable(GL_DEPTH_TEST);
\t\tglDepthFunc(GL_LESS);
\t\tglBlendColor(0.0f,0.0f,0.0f,1.0f);
\t}
\telse
\t\tglBlendColor(0.0f,0.0f,0.0f,0.50f);
\tglBlendFuncSeparate(GL_CONSTANT_ALPHA,GL_ONE_MINUS_CONSTANT_ALPHA,GL_ONE,GL_ZERO);
''')
sub('''\tif(wasBlend)glEnable(GL_BLEND);else glDisable(GL_BLEND);
\tif(wasDepth)glEnable(GL_DEPTH_TEST);else glDisable(GL_DEPTH_TEST);
\tif(wasCull)glEnable(GL_CULL_FACE);else glDisable(GL_CULL_FACE);''',
'''\tif(wasBlend)glEnable(GL_BLEND);else glDisable(GL_BLEND);
\tif(wasDepth)glEnable(GL_DEPTH_TEST);else glDisable(GL_DEPTH_TEST);
\tif(nativeDepthQA)
\t{
\t\tglDepthMask(oldDepthMask);
\t\tglDepthFunc((GLenum)oldDepthFunc);
\t\tglClearDepth((GLdouble)oldDepthClear);
\t}
\tif(wasCull)glEnable(GL_CULL_FACE);else glDisable(GL_CULL_FACE);''')
p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('DEPTH_QA_PATCHED',p,'new_sha256',hashlib.sha256(p.read_bytes()).hexdigest())
print('EXPERIMENT_MARKER=debug/level_pc_gpu_depth_stress.enable, DEFAULT_OFF')
