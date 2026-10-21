from pathlib import Path
import hashlib
r=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
pc=r/'platform'/'native_level_pc.c'
gpu=r/'platform'/'native_gpu.c'
backup=r/'backups'/'pc_gpu_depth_interop_20261009'
backup.mkdir(parents=True,exist_ok=True)
original={}
for path in (pc,gpu):
    raw=path.read_bytes()
    store=backup/(path.name+'.before')
    if not store.exists():store.write_bytes(raw)
    assert store.read_bytes()==raw,('Concurrent change found',path)
    original[path]=raw.decode('utf8').replace('\r\n','\n')
def patch(path,old,new,n=1):
    s=original[path]
    assert s.count(old)==n,(path.name,s.count(old),old[:115])
    original[path]=s.replace(old,new)
# PS1 GTE SZ depth interop marker only in material preview when measuring stress.
patch(pc,'''static int NativeRenderer_LevelPCStressDepthQA(void)
{''',
'''static int NativeRenderer_LevelPCStressInteropQA(void)
{
\tstatic int checked, enabled;
\tif (!checked)
\t{
\t\tFILE *f=fopen("debug/level_pc_depth_interop_stress.enable","rb");
\t\tenabled=(f!=NULL);
\t\tif (f)fclose(f);
\t\tchecked=1;
\t}
\treturn enabled && NativePerf_IsStressTestMeasuring();
}

static int NativeRenderer_LevelPCStressDepthQA(void)
{''')
# Two GLSL functions wireframe and material: only material shader modified. #version 140.
t=original[pc]
start=t.index('static int NativeRenderer_LevelPCEnsureMaterialShader(')
end=t.index('static int NativeRenderer_LevelPCStressInteropQA(')
mat=t[start:end]
assert mat.count('''\t\t"uniform float u_wide;\\n"''')==1
mat=mat.replace('''\t\t"uniform float u_wide;\\n"''','''\t\t"uniform float u_wide;\\n"
\t\t"uniform int u_depthInterop;\\n"''',1)
assert mat.count('''\t\t" gl_Position=vec4(clipXY,eye.z-2.0*nearZ,eye.z);\\n"''')==1
mat=mat.replace('''\t\t" gl_Position=vec4(clipXY,eye.z-2.0*nearZ,eye.z);\\n"''',
'''\t\t" float psxZ=clamp(eye.z/65535.0,0.00005,0.9999);\\n"
\t\t" gl_Position=vec4(clipXY,u_depthInterop>0 ? eye.z*(2.0*psxZ-1.0) : eye.z-2.0*nearZ,eye.z);\\n"
\t\t" gl_ClipDistance[0]=eye.z-nearZ;\\n"''',1)
original[pc]=t[:start]+mat+t[end:]
# GL_CLIP_DISTANCE must be saved and restored only while using PS1-compatible depth.
patch(pc,'''static u64 previewFrameCount, previewFaces, previewDriverDraws;
\tif (!multiDrawChecked)''',
'''static u64 previewFrameCount, previewFaces, previewDriverDraws;
\tconst int depthInteropQA=NativeRenderer_LevelPCStressInteropQA() && nativeDepthQA;
\tconst GLboolean wasClip0=glIsEnabled(GL_CLIP_DISTANCE0);
\tif (!multiDrawChecked)''')
patch(pc,'''glBlendFuncSeparate(GL_CONSTANT_ALPHA,GL_ONE_MINUS_CONSTANT_ALPHA,GL_ONE,GL_ZERO);

\tif (multiDrawEnabled)''',
'''glBlendFuncSeparate(GL_CONSTANT_ALPHA,GL_ONE_MINUS_CONSTANT_ALPHA,GL_ONE,GL_ZERO);
\tif(depthInteropQA && availableDepth>0) glEnable(GL_CLIP_DISTANCE0);

\tif (multiDrawEnabled)''')
patch(pc,'''glUniform1f(pc->texWide[mode],pc->wide?0.75f:1.0f);
\t\t\tglMultiDrawArrays''',
'''glUniform1f(pc->texWide[mode],pc->wide?0.75f:1.0f);
\t\t\tglUniform1i(glGetUniformLocation(pc->textureProgram[mode],"u_depthInterop"),
\t\t\t\tdepthInteropQA && availableDepth>0);
\t\t\tglMultiDrawArrays''')
patch(pc,'''glUniform1f(pc->texWide[mode],pc->wide?0.75f:1.0f);
\t\t\t\t\tlastMode=mode;''',
'''glUniform1f(pc->texWide[mode],pc->wide?0.75f:1.0f);
\t\t\t\t\tglUniform1i(glGetUniformLocation(pc->textureProgram[mode],"u_depthInterop"),
\t\t\t\t\t\tdepthInteropQA && availableDepth>0);
\t\t\t\t\tlastMode=mode;''')
patch(pc,'''if(wasCull)glEnable(GL_CULL_FACE);else glDisable(GL_CULL_FACE);
\tif(wasScissor)glEnable(GL_SCISSOR_TEST);else glDisable(GL_SCISSOR_TEST);
\tglBindVertexArray''',
'''if(wasClip0)glEnable(GL_CLIP_DISTANCE0);else glDisable(GL_CLIP_DISTANCE0);
\tif(wasCull)glEnable(GL_CULL_FACE);else glDisable(GL_CULL_FACE);
\tif(wasScissor)glEnable(GL_SCISSOR_TEST);else glDisable(GL_SCISSOR_TEST);
\tglBindVertexArray''')
# Optional PS1 metadata-based z test. If native GTE sideband is missing, retain OT rasterization.
patch(gpu,'''void DrawSplit(const GPUDrawSplit *split)
{''',
'''static int NativeGpu_LevelPCDepthInteropStressEnabled(void)
{
\tstatic int checked, enabled;
\tif (!checked)
\t{
\t\tFILE *f=fopen("debug/level_pc_depth_interop_stress.enable","rb");
\t\tenabled=(f!=NULL);
\t\tif (f)fclose(f);
\t\tchecked=1;
\t}
\treturn enabled && NativePerf_IsStressTestMeasuring();
}

void DrawSplit(const GPUDrawSplit *split)
{''')
patch(gpu,'''NativeRenderer_GetExperimentalZBuffer() &&
\t\tsplit->nativeDepthCandidate &&
\t\tdrawOnScreen &&''',
'''NativeRenderer_GetExperimentalZBuffer() &&
\t\t(split->nativeDepthCandidate || NativeGpu_LevelPCDepthInteropStressEnabled()) &&
\t\tdrawOnScreen &&''')
# Audit split coverage without another full vertex scan
patch(gpu,'''NativeRenderer_SetExperimentalDepthEligible(
\t\tNativeRenderer_GetExperimentalZBuffer() &&''',
'''\t/* Experimental interop makes full-depth retail PS1 triangles eligible,
\t * while unprojected UI, particles and ambiguous vertices remain OT-only. */
\tNativeRenderer_SetExperimentalDepthEligible(
\t\tNativeRenderer_GetExperimentalZBuffer() &&''')
for p in (pc,gpu):
    data=original[p].replace('\n','\r\n').encode('utf8')
    p.write_bytes(data)
    print('PATCHED',p.name,'SHA256',hashlib.sha256(data).hexdigest())
print('STRESS_ONLY_MARKER=debug/level_pc_depth_interop_stress.enable')
print('PS1 without complete GTE SZ metadata remains retail ordering, normal play unchanged')
