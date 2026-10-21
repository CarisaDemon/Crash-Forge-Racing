from pathlib import Path
import hashlib,re
r=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
p=r/'platform'/'native_level_pc.c'
bk=r/'backups'/'pc_gpu_depth_scale_20261009'
bk.mkdir(parents=True,exist_ok=True)
raw=p.read_bytes()
save=bk/'native_level_pc.c.before'
if not save.exists():save.write_bytes(raw)
assert save.read_bytes()==raw,'Other modifications detected'
s=raw.decode('utf8').replace('\r\n','\n')
def replace(old,new):
 global s
 assert s.count(old)==1,(old[:70],s.count(old))
 s=s.replace(old,new,1)
replace('''\t\t"uniform int u_depthInterop;\\n"''',
'''\t\t"uniform int u_depthInterop;\\n"
\t\t"uniform float u_depthScale;\\n"''')
replace('''\t\t" float psxZ=clamp(eye.z/65535.0,0.00005,0.9999);\\n"''',
'''\t\t" float psxZ=clamp(eye.z*u_depthScale/65535.0,0.00005,0.9999);\\n"''')
replace('''static int NativeRenderer_LevelPCStressInteropQA(void)
{''',
'''/* A/B-only depth scale, values 0.25..8.0; marker is read once per process.
 * This adjusts only GPU occlusion Z, NEVER world position/collision/physics. */
static float NativeRenderer_LevelPCInteropDepthScaleQA(void)
{
\tstatic int checked;
\tstatic float scale=1.0f;
\tif (!checked)
\t{
\t\tFILE *f=fopen("debug/level_pc_gpu_depth_scale_stress.txt","rb");
\t\tif (f)
\t\t{
\t\t\tfloat value=0.0f;
\t\t\tif (fscanf(f,"%f",&value)==1 && value>=0.25f && value<=8.0f)
\t\t\t\tscale=value;
\t\t\tfclose(f);
\t\t}
\t\tchecked=1;
\t\tPlatform_Log("[LEVEL PC GPU] stress depth-world scale=%.4f\\n",(double)scale);
\t}
\treturn scale;
}

static int NativeRenderer_LevelPCStressInteropQA(void)
{''')
replace('''\tconst int depthInteropQA=NativeRenderer_LevelPCStressInteropQA() && nativeDepthQA;
\tconst GLboolean wasClip0=glIsEnabled(GL_CLIP_DISTANCE0);''',
'''\tconst int depthInteropQA=NativeRenderer_LevelPCStressInteropQA() && nativeDepthQA;
\tconst float depthInteropScale=depthInteropQA ?
\t\tNativeRenderer_LevelPCInteropDepthScaleQA() : 1.0f;
\tconst GLboolean wasClip0=glIsEnabled(GL_CLIP_DISTANCE0);''')
a=re.compile(r'^(?P<indent>[\t ]*)glUniform1i\(glGetUniformLocation\(pc->textureProgram\[mode\],"u_depthInterop"\),\n(?P<indent2>[\t ]*)depthInteropQA && availableDepth>0\);',re.M)
def f(m):
 return m.group(0)+'\n'+m.group('indent')+'glUniform1f(glGetUniformLocation(pc->textureProgram[mode],"u_depthScale"),\n'+m.group('indent2')+'depthInteropScale);'
s,n=a.subn(f,s)
assert n==2,n
p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('DEPTH_SCALE_TEST_SWITCH_IMPLEMENTED',p)
print('OLD_SHA',hashlib.sha256(raw).hexdigest(),'NEW_SHA',hashlib.sha256(p.read_bytes()).hexdigest())
