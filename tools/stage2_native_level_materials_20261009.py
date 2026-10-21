from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
paths=[root/'platform'/'native_level_pc.c',
       root/'game'/'226'/'226_00_DrawLevelOvr1P.c',
       root/'include'/'platform'/'native_renderer.h',
       root/'platform'/'native_gte_core.c']
bak=root/'backups'/'native_level_pc_materials_20261009'
bak.mkdir(parents=True,exist_ok=True)
s={}
for p in paths:
    b=p.read_bytes()
    dst=bak/(p.name+'.before')
    if not dst.exists():dst.write_bytes(b)
    assert dst.read_bytes()==b
    s[p]=b.decode('utf-8').replace('\r\n','\n')
    print('BACKUP',dst,'SHA256',hashlib.sha256(b).hexdigest(),flush=True)

def swap(p,old,new,tag):
    c=s[p].count(old)
    if c!=1:raise RuntimeError('Patch '+tag+' expected 1 occurrence, got '+str(c))
    s[p]=s[p].replace(old,new,1)
    print('PATCHED',tag,flush=True)

vbo,gam,hdr,gte=paths
# Groundwork for future level mesh: upload CPU-prepared face-specific PS1
# material data into GPU VBO (still opt-in, existing draw untouched).
swap(vbo,
'#define NATIVE_LEVEL_PC_MAX_BLOCKS (131072)',
'#define NATIVE_LEVEL_PC_MAX_BLOCKS (131072)\n#define NATIVE_LEVEL_PC_TEXTURE_MODES (3)',
'constants')
swap(vbo,
'''	GLint uWide;
	int blockCount;''',
'''	GLint uWide;
	GLuint textureProgram[NATIVE_LEVEL_PC_TEXTURE_MODES];
	GLint texViewMatrix[NATIVE_LEVEL_PC_TEXTURE_MODES];
	GLint texViewTranslation[NATIVE_LEVEL_PC_TEXTURE_MODES];
	GLint texScreen[NATIVE_LEVEL_PC_TEXTURE_MODES];
	GLint texViewport[NATIVE_LEVEL_PC_TEXTURE_MODES];
	GLint texWide[NATIVE_LEVEL_PC_TEXTURE_MODES];
	u8 *faceType; /* block index * 4 + face index; 0..2 or 255 disabled */
	int blockCount;''','struct material')
swap(vbo,
'''static struct NativeLevelPCMesh s_nativeLevelPC;

int NativeRenderer_LevelPCEnabled(void)
{''',
'''static struct NativeLevelPCMesh s_nativeLevelPC;

static int NativeRenderer_LevelPCPreviewMode(void)
{
	static int checked;
	static int mode;
	if (!checked)
	{
		FILE *textured = fopen("debug/level_pc_material_preview.enable", "rb");
		FILE *wire = NULL;
		if (textured != NULL)
		{
			mode = 2;
			fclose(textured);
		}
		else
		{
			wire = fopen("debug/level_pc_preview.enable", "rb");
			if (wire != NULL) {mode = 1; fclose(wire);}
		}
		checked = 1;
	}
	return mode;
}

int NativeRenderer_LevelPCEnabled(void)
{''','preview mode')
swap(vbo,
'''	static int checked = 0;
	static int enabled = 0;
	if (!checked)
	{
		FILE *f = fopen("debug/level_pc_preview.enable", "rb");
		enabled = (f != NULL);
		if (f != NULL) fclose(f);
		checked = 1;
	}
	return enabled;
}''',
'''	return NativeRenderer_LevelPCPreviewMode() != 0;
}''','preview enabled')
swap(vbo,
'''	if (s_nativeLevelPC.debugProgram != 0) glDeleteProgram(s_nativeLevelPC.debugProgram);
	memset(&s_nativeLevelPC, 0, sizeof(s_nativeLevelPC));''',
'''	if (s_nativeLevelPC.debugProgram != 0) glDeleteProgram(s_nativeLevelPC.debugProgram);
	for (int i = 0; i < NATIVE_LEVEL_PC_TEXTURE_MODES; ++i)
		if (s_nativeLevelPC.textureProgram[i]) glDeleteProgram(s_nativeLevelPC.textureProgram[i]);
	free(s_nativeLevelPC.faceType);
	memset(&s_nativeLevelPC, 0, sizeof(s_nativeLevelPC));''',
'reset resources')
swap(vbo,
'''int NativeRenderer_LevelPCUpload(const void *meshKey, const NativeLevelPCVertex *vertices, int vertexCount, int blockCount)
{''',
'''int NativeRenderer_LevelPCUpload(const void *meshKey, const NativeLevelPCVertex *vertices, const u8 *faceTypes,
	int vertexCount, int blockCount)
{''','upload signature')
swap(vbo,
'''	if (meshKey == NULL || vertices == NULL || blockCount < 1 ||''',
'''	if (meshKey == NULL || vertices == NULL || faceTypes == NULL || blockCount < 1 ||''','validate inputs')
swap(vbo,
'''	s_nativeLevelPC.vbo = 0;
	s_nativeLevelPC.vao = 0;
	s_nativeLevelPC.valid = 0;''',
'''	s_nativeLevelPC.vbo = 0;
	s_nativeLevelPC.vao = 0;
	s_nativeLevelPC.valid = 0;
	free(s_nativeLevelPC.faceType);
	s_nativeLevelPC.faceType = NULL;''','release previous materials')
swap(vbo,
'''	glEnableVertexAttribArray(a_color);
	glVertexAttribPointer(a_position, 4, GL_FLOAT, GL_FALSE,
		sizeof(NativeLevelPCVertex), (void *)offsetof(NativeLevelPCVertex, x));
	glVertexAttribPointer(a_color, 4, GL_UNSIGNED_BYTE, GL_TRUE,
		sizeof(NativeLevelPCVertex), (void *)offsetof(NativeLevelPCVertex, r));''',
'''	glEnableVertexAttribArray(a_color);
	glEnableVertexAttribArray(a_texcoord);
	glVertexAttribPointer(a_position, 4, GL_FLOAT, GL_FALSE,
		sizeof(NativeLevelPCVertex), (void *)offsetof(NativeLevelPCVertex, x));
	glVertexAttribPointer(a_texcoord, 4, GL_FLOAT, GL_FALSE,
		sizeof(NativeLevelPCVertex), (void *)offsetof(NativeLevelPCVertex, u));
	glVertexAttribPointer(a_color, 4, GL_UNSIGNED_BYTE, GL_TRUE,
		sizeof(NativeLevelPCVertex), (void *)offsetof(NativeLevelPCVertex, r));''','texture VAO attribute')
swap(vbo,
'''	s_nativeLevelPC.meshKey = meshKey;
	s_nativeLevelPC.blockCount = blockCount;''',
'''	s_nativeLevelPC.faceType = (u8 *)malloc((size_t)blockCount * 4u);
	if (s_nativeLevelPC.faceType == NULL)
	{
		glDeleteBuffers(1, &s_nativeLevelPC.vbo);
		glDeleteVertexArrays(1, &s_nativeLevelPC.vao);
		s_nativeLevelPC.vbo = s_nativeLevelPC.vao = 0;
		return 0;
	}
	memcpy(s_nativeLevelPC.faceType, faceTypes, (size_t)blockCount * 4u);
	s_nativeLevelPC.meshKey = meshKey;
	s_nativeLevelPC.blockCount = blockCount;''','own materials')
# Fragment shader is PSX renderer's existing VRAM sampling logic. No new
# palette/UV algorithm: only world-space vertex transformation is replaced.
add=r'''/* Material-correct resident-world preview:
 * Reuse the existing pixel-exact PS1 VRAM palette fragment shaders; only the
 * vertex stage transforms world-space quadblock vertices directly on the GPU.
 * This is NOT the shipping path yet: transparencies/OT ordering must be
 * validated before any of the retail packet writers can be skipped. */
static int NativeRenderer_LevelPCEnsureMaterialShader(int mode)
{
	struct NativeLevelPCMesh *pc = &s_nativeLevelPC;
	static const char vs[] =
		"#version 140\n"
		"in vec4 a_position;\n"
		"in vec4 a_texcoord;\n"
		"in vec4 a_color;\n"
		"uniform mat3 u_viewM;\n"
		"uniform vec3 u_viewT;\n"
		"uniform float u_screen;\n"
		"uniform vec2 u_viewport;\n"
		"uniform float u_wide;\n"
		"out vec4 v_texcoord;\n"
		"out vec3 v_texcoord_persp;\n"
		"out vec4 v_color;\n"
		"out vec4 v_page_clut;\n"
		"out vec2 v_ditherCoord;\n"
		"out float v_z;\n"
		"void main() {\n"
		" vec3 eye=u_viewM*a_position.xyz + u_viewT;\n"
		" float depth=max(eye.z,1.0);\n"
		" vec2 screen=eye.xy*(u_screen/depth);\n"
		" screen.x *= u_wide;\n"
		" vec2 ndc=vec2(screen.x*2.0/u_viewport.x,-screen.y*2.0/u_viewport.y);\n"
		" gl_Position=vec4(ndc,clamp(depth/65535.0*2.0-1.0,-0.9999,0.9999),1.0);\n"
		" v_ditherCoord=screen + u_viewport * 0.5;\n"
		" v_texcoord=vec4(a_texcoord.xy,2.0,a_texcoord.w);\n"
		" float q=4096.0/depth;\n"
		" v_texcoord_persp=vec3(v_texcoord.xy*q,q);\n"
		" v_color=a_color;\n"
		" v_color.xyz *= 2.0;\n"
		" v_page_clut.x=fract(a_position.w/16.0)*1024.0 + 0.00025;\n"
		" v_page_clut.y=floor(a_position.w/16.0)*256.0 + 0.00025;\n"
		" v_page_clut.z=fract(a_texcoord.z/64.0) + 0.00025;\n"
		" v_page_clut.w=floor(a_texcoord.z/64.0)/512.0 + 0.00025;\n"
		" v_z=(gl_Position.z-40.0)*0.005;\n"
		"}\n";
	static const char fragHeader[] =
		"#version 140\n"
		"#define varying in\n"
		"#define texture2D texture\n"
		"out vec4 fragColor;\n";
	const char *shaderBody[3] = {gte_shader_4, gte_shader_8, gte_shader_16};
	const char *fragmentSources[4] = {
		fragHeader, gpu_shader_common, GPU_DITHERING, NULL
	};
	GLuint vertex,fragment,program;
	GLint ok=0;
	if (mode < 0 || mode >= NATIVE_LEVEL_PC_TEXTURE_MODES) return 0;
	if (pc->textureProgram[mode] != 0) return 1;
	fragmentSources[3] = shaderBody[mode];
	vertex=NativeRenderer_LevelPCCompileShader(GL_VERTEX_SHADER,vs);
	if (!vertex) return 0;
	fragment=glCreateShader(GL_FRAGMENT_SHADER);
	glShaderSource(fragment,4,fragmentSources,NULL);
	glCompileShader(fragment);
	glGetShaderiv(fragment,GL_COMPILE_STATUS,&ok);
	if (!ok)
	{
		char message[768]={0};
		glGetShaderInfoLog(fragment,sizeof(message),NULL,message);
		Platform_LogError("[LEVEL PC GPU] textured shader compile failed: %s\n",message);
		glDeleteShader(fragment);
		glDeleteShader(vertex);
		return 0;
	}
	program=glCreateProgram();
	glAttachShader(program,vertex);
	glAttachShader(program,fragment);
	glBindAttribLocation(program,a_position,"a_position");
	glBindAttribLocation(program,a_texcoord,"a_texcoord");
	glBindAttribLocation(program,a_color,"a_color");
	glLinkProgram(program);
	glDeleteShader(vertex);
	glDeleteShader(fragment);
	glGetProgramiv(program,GL_LINK_STATUS,&ok);
	if (!ok)
	{
		char message[768]={0};
		glGetProgramInfoLog(program,sizeof(message),NULL,message);
		Platform_LogError("[LEVEL PC GPU] textured shader link failed: %s\n",message);
		glDeleteProgram(program);
		return 0;
	}
	pc->textureProgram[mode]=program;
	pc->texViewMatrix[mode]=glGetUniformLocation(program,"u_viewM");
	pc->texViewTranslation[mode]=glGetUniformLocation(program,"u_viewT");
	pc->texScreen[mode]=glGetUniformLocation(program,"u_screen");
	pc->texViewport[mode]=glGetUniformLocation(program,"u_viewport");
	pc->texWide[mode]=glGetUniformLocation(program,"u_wide");
	glUseProgram(program);
	glUniform1i(glGetUniformLocation(program,"s_texture"),0);
	glUniform1i(glGetUniformLocation(program,"s_rgLut"),1);
	glUniform1i(glGetUniformLocation(program,"bilinearFilter"),g_cfg_bilinearFiltering);
	glUniform1i(glGetUniformLocation(program,"psxSemiTransPass"),0);
	glUniform1i(glGetUniformLocation(program,"psxDrawMaskSet"),0);
	glUniform1i(glGetUniformLocation(program,"psxTextureOutputStp"),0);
	glUseProgram(0);
	return 1;
}

static void NativeRenderer_LevelPCDrawTextured(void)
{
	struct NativeLevelPCMesh *pc=&s_nativeLevelPC;
	GLint oldProgram=0,oldVao=0,oldBuffer=0,oldTextureActive=0;
	GLint oldTex0=0,oldTex1=0,oldSrcRGB=GL_ONE,oldDstRGB=GL_ZERO;
	GLint oldSrcA=GL_ONE,oldDstA=GL_ZERO,oldEqRGB=GL_FUNC_ADD,oldEqA=GL_FUNC_ADD;
	GLfloat oldBlendColor[4]={0};
	GLboolean wasBlend=glIsEnabled(GL_BLEND);
	GLboolean wasDepth=glIsEnabled(GL_DEPTH_TEST);
	GLboolean wasCull=glIsEnabled(GL_CULL_FACE);
	GLboolean wasScissor=glIsEnabled(GL_SCISSOR_TEST);
	int lastMode=-1;
	glGetIntegerv(GL_CURRENT_PROGRAM,&oldProgram);
	glGetIntegerv(GL_VERTEX_ARRAY_BINDING,&oldVao);
	glGetIntegerv(GL_ARRAY_BUFFER_BINDING,&oldBuffer);
	glGetIntegerv(GL_ACTIVE_TEXTURE,&oldTextureActive);
	glGetIntegerv(GL_BLEND_SRC_RGB,&oldSrcRGB);
	glGetIntegerv(GL_BLEND_DST_RGB,&oldDstRGB);
	glGetIntegerv(GL_BLEND_SRC_ALPHA,&oldSrcA);
	glGetIntegerv(GL_BLEND_DST_ALPHA,&oldDstA);
	glGetIntegerv(GL_BLEND_EQUATION_RGB,&oldEqRGB);
	glGetIntegerv(GL_BLEND_EQUATION_ALPHA,&oldEqA);
	glGetFloatv(GL_BLEND_COLOR,oldBlendColor);
	glActiveTexture(GL_TEXTURE0);
	glGetIntegerv(GL_TEXTURE_BINDING_2D,&oldTex0);
	glActiveTexture(GL_TEXTURE1);
	glGetIntegerv(GL_TEXTURE_BINDING_2D,&oldTex1);
	glBindTexture(GL_TEXTURE_2D,s_rgLutTexture);
	glActiveTexture(GL_TEXTURE0);
	glBindTexture(GL_TEXTURE_2D,NativeRenderer_GetVRAMTexture());

	/* Alpha overlay lets the developer compare the real PS1 output under
	 * the resident geometry without corrupting the normally rendered game.
	 * Keep depth/blend/viewport side effects isolated from the retail path. */
	glBindVertexArray(pc->vao);
	glDisable(GL_DEPTH_TEST);
	glDisable(GL_CULL_FACE);
	glDisable(GL_SCISSOR_TEST);
	glEnable(GL_BLEND);
	glBlendEquationSeparate(GL_FUNC_ADD,GL_FUNC_ADD);
	glBlendColor(0.0f,0.0f,0.0f,0.50f);
	glBlendFuncSeparate(GL_CONSTANT_ALPHA,GL_ONE_MINUS_CONSTANT_ALPHA,GL_ONE,GL_ZERO);

	for(int i=0;i<pc->queueCount;++i)
	{
		const int quad=pc->queued[i];
		for(int face=0;face<4;++face)
		{
			const int mode=pc->faceType[quad*4+face];
			if (mode>=NATIVE_LEVEL_PC_TEXTURE_MODES) continue;
			if (!NativeRenderer_LevelPCEnsureMaterialShader(mode)) continue;
			if(lastMode!=mode)
			{
				glUseProgram(pc->textureProgram[mode]);
				glUniformMatrix3fv(pc->texViewMatrix[mode],1,GL_FALSE,pc->matrix);
				glUniform3fv(pc->texViewTranslation[mode],1,pc->translation);
				glUniform1f(pc->texScreen[mode],(float)pc->screen);
				glUniform2f(pc->texViewport[mode],(float)pc->viewportW,(float)pc->viewportH);
				glUniform1f(pc->texWide[mode],pc->wide?0.75f:1.0f);
				lastMode=mode;
			}
			glDrawArrays(GL_TRIANGLES,
				quad*NATIVE_LEVEL_PC_VERTS_PER_BLOCK+face*6,6);
		}
	}
	glBlendEquationSeparate((GLenum)oldEqRGB,(GLenum)oldEqA);
	glBlendFuncSeparate((GLenum)oldSrcRGB,(GLenum)oldDstRGB,
		(GLenum)oldSrcA,(GLenum)oldDstA);
	glBlendColor(oldBlendColor[0],oldBlendColor[1],
		oldBlendColor[2],oldBlendColor[3]);
	if(wasBlend)glEnable(GL_BLEND);else glDisable(GL_BLEND);
	if(wasDepth)glEnable(GL_DEPTH_TEST);else glDisable(GL_DEPTH_TEST);
	if(wasCull)glEnable(GL_CULL_FACE);else glDisable(GL_CULL_FACE);
	if(wasScissor)glEnable(GL_SCISSOR_TEST);else glDisable(GL_SCISSOR_TEST);
	glBindVertexArray((GLuint)oldVao);
	glBindBuffer(GL_ARRAY_BUFFER,(GLuint)oldBuffer);
	glActiveTexture(GL_TEXTURE0);
	glBindTexture(GL_TEXTURE_2D,(GLuint)oldTex0);
	glActiveTexture(GL_TEXTURE1);
	glBindTexture(GL_TEXTURE_2D,(GLuint)oldTex1);
	glActiveTexture((GLenum)oldTextureActive);
	glUseProgram((GLuint)oldProgram);
	pc->queueCount=0;
}

'''
# Place after NativeRenderer_LevelPCEnsureShader, before public draw function.
swap(vbo,
'''void NativeRenderer_LevelPCDrawQueued(void)
{
	struct NativeLevelPCMesh *pc=&s_nativeLevelPC;''',
add+'''void NativeRenderer_LevelPCDrawQueued(void)
{
	struct NativeLevelPCMesh *pc=&s_nativeLevelPC;
	if (pc->queueCount && pc->valid &&
	    NativeRenderer_LevelPCPreviewMode() == 2)
	{
		NativeRenderer_LevelPCDrawTextured();
		return;
	}''','gpu material shader and draw')
# Change upload logging to reflect resident data is now material complete.
swap(vbo,'''(preview-only)\\n",''','''(material-ready preview)\\n",''','upload log')
swap(hdr,
'''int NativeRenderer_LevelPCUpload(const void *meshKey, const NativeLevelPCVertex *vertices, int vertexCount, int blockCount);''',
'''int NativeRenderer_LevelPCUpload(const void *meshKey, const NativeLevelPCVertex *vertices, const u8 *faceTypes,
	int vertexCount, int blockCount);''','header signature')

# Check function defined below compiler; declare before first call.
swap(gam,
'''static const int sDrawLevelOvr1PGridFaceIndices[4][4] = {''',
'''static struct TextureLayout *DrawLevelOvr1P_ResolveTexturePointerChecked(uintptr_t texturePtr);
static const int sDrawLevelOvr1PGridFaceIndices[4][4] = {''',
'checked material pointer forward decl')
swap(gam,
'''        NativeLevelPCVertex *gpuVertices =
            (NativeLevelPCVertex *)calloc(n * 24u, sizeof(*gpuVertices));
        if (gpuVertices != NULL)
        {
            for (size_t qi = 0; qi < n; ++qi)
            {
                if (!out[qi].valid) continue;''',
'''        NativeLevelPCVertex *gpuVertices =
            (NativeLevelPCVertex *)calloc(n * 24u, sizeof(*gpuVertices));
        u8 *gpuFaceTypes = (u8 *)malloc(n * 4u);
        if (gpuFaceTypes != NULL) memset(gpuFaceTypes, 255, n * 4u);
        if (gpuVertices != NULL && gpuFaceTypes != NULL)
        {
            for (size_t qi = 0; qi < n; ++qi)
            {
                if (!out[qi].valid) continue;''',
'allocate material slots')
swap(gam,
'''                for (int face = 0; face < 4; ++face)
                {
                    for (int j = 0; j < 6; ++j)
                    {
                        const int gridIndex = sDrawLevelOvr1PGridFaceIndices[face][faceToTriangle[j]];''',
'''                for (int face = 0; face < 4; ++face)
                {
                    const struct TextureLayout *tex =
                        DrawLevelOvr1P_ResolveTexturePointerChecked(
                            (uintptr_t)mesh->ptrQuadBlockArray[qi].ptr_texture_mid[face]);
                    int format=tex?((tex->tpage>>7)&3):3;
                    if(format<3) gpuFaceTypes[qi*4u+(size_t)face]=(u8)format;
                    for (int j = 0; j < 6; ++j)
                    {
                        const int corner=faceToTriangle[j];
                        const int gridIndex = sDrawLevelOvr1PGridFaceIndices[face][corner];''',
'material per face')
swap(gam,
'''                        dst->z = (float)v->pos.z;
                        dst->r = v->color_hi[0];''',
'''                        dst->z = (float)v->pos.z;
                        if (tex && format<3)
                        {
                            const u8 U[4]={tex->u0,tex->u1,tex->u2,tex->u3};
                            const u8 V[4]={tex->v0,tex->v1,tex->v2,tex->v3};
                            dst->u=(float)U[corner];
                            dst->v=(float)V[corner];
                            dst->page=(float)(tex->tpage & 0x1f);
                            dst->clut=(float)tex->clut;
                            dst->dither=0.0f;
                        }
                        dst->r = v->color_hi[0];''','VBO PS1 texture metadata')
swap(gam,
'''            NativeRenderer_LevelPCUpload(mesh->ptrQuadBlockArray, gpuVertices, (int)(n * 24u), (int)n);
            free(gpuVertices);
        }
    }''',
'''            NativeRenderer_LevelPCUpload(mesh->ptrQuadBlockArray, gpuVertices, gpuFaceTypes,
                (int)(n * 24u), (int)n);
        }
        free(gpuVertices);
        free(gpuFaceTypes);
    }''','upload material and release scratch')
# exact original GTE leading zero count: builtin emits hardware BSR/LZCNT on x86
# and returns 32 for zero, keeping PS1 negative complement logic.
swap(gte,
'''	if (!lzcr)
	{
		return 32;
	}

	lzcr |= lzcr >> 1;''',
'''	if (!lzcr)
	{
		return 32;
	}

#if defined(CTR_NATIVE) && defined(__GNUC__)
	/* Exact GTE LZCR semantics, native single-instruction leading-zero.
	 * Signed input has already been complemented above. */
	return (u32)__builtin_clz(lzcr);
#endif

	lzcr |= lzcr >> 1;''','native GTE CLZ hardware fast-path')
# final validations
assert s[vbo].count('NativeRenderer_LevelPCEnsureMaterialShader')>=2
assert 'level_pc_material_preview.enable' in s[vbo]
assert s[gam].count('NativeRenderer_LevelPCUpload(')==1
for p in paths:
    p.write_bytes(s[p].replace('\n','\r\n').encode('utf-8'))
    print('MODIFIED',p,'SHA256',hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
print('STAGE2_MATERIAL_VERTEX_SHADER_AND_HARDWARE_CLZ_APPLIED')
