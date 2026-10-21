"""Attach true GL shader rendering into a private 128x128 FBO for safe GPU model QA."""
from pathlib import Path
import hashlib,shutil
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
p=root/'platform/native_gpu_model_qa.c'
raw=p.read_bytes()
sha='c32af2a30f3e0c007d5016731e0cc2ad0466516ff4f6c0b6790f2959145201f5'
assert hashlib.sha256(raw).hexdigest()==sha, 'Source changed since read'
assert b'NativeGpuModelQaDrawShaderProbe' not in raw
eol=b'\r\n' if b'\r\n' in raw else b'\n'
def e(s):return s.encode('ascii').replace(b'\n',eol)
anchor=e('void NativeGpuModel_FlushStaged(void)\n{')
assert raw.count(anchor)==1
insert=e(r'''/* First real GPU-side vertex processing/draw. Never touches game pixels:
 * rasterize an already resident OBJ with GPU vertex shader into a private
 * 128x128 framebuffer, verify nonempty output, restore all relevant GL state.
 * This validates VBO layout/shader/fbo on RX570 before OT-depth integration. */
static void NativeGpuModelQaDrawShaderProbe(void)
{
    static int checked,enabled,done;
    if(!checked)
    {
        FILE *f=fopen("debug/gpu_models_shader_probe_qa.enable","rb");
        enabled=(f!=NULL);
        if(f)fclose(f);
        checked=1;
    }
    if(done || !enabled || s_gpuModelQACount<=0 ||
       !NativePerf_IsStressTestMeasuring())
        return;
    done=1;
    const struct NativeGpuModelQAEntry *entry=&s_gpuModelQA[0];
    if(entry->mesh==NULL || entry->mesh->triangles==NULL ||
       entry->triangleSource!=entry->mesh->triangles || entry->vao==0)
        return;

    static const char vs[]=
        "#version 140\n"
        "in vec3 a_position;\n"
        "in vec3 a_rgb;\n"
        "in float a_wheel;\n"
        "uniform vec3 u_center;\n"
        "uniform vec3 u_range;\n"
        "uniform float u_spin;\n"
        "out vec3 v_rgb;\n"
        "void main() {\n"
        " vec3 p=a_position;\n"
        " if(a_wheel>=0.0) {\n"
        "  float s=sin(u_spin), c=cos(u_spin);\n"
        "  p.yz=vec2(c*p.y-s*p.z,s*p.y+c*p.z);\n"
        " }\n"
        " gl_Position=vec4((p-u_center)*u_range*0.84,0.0,1.0);\n"
        " v_rgb=clamp(a_rgb,vec3(0.14),vec3(1.0));\n"
        "}\n";
    static const char fs[]=
        "#version 140\n"
        "in vec3 v_rgb;\n"
        "out vec4 outColor;\n"
        "void main(){ outColor=vec4(v_rgb,1.0); }\n";

    GLuint vertex=0,fragment=0,program=0,fb=0,color=0;
    GLint ok=0;
    GLint oldDrawFbo=0,oldReadFbo=0,oldVao=0,oldProgram=0;
    GLint oldActiveTex=0,oldBoundTex=0,oldPackAlign=4;
    GLint oldViewport[4]={0};
    GLfloat oldClearColor[4]={0};
    GLboolean oldBlend,oldDepth,oldStencil,oldScissor,oldCull,oldClip0;
    u8 pixels[128*128*4]={0};
    int activePixels=0,glError=0,shaderLinked=0;

    oldBlend=glIsEnabled(GL_BLEND);
    oldDepth=glIsEnabled(GL_DEPTH_TEST);
    oldStencil=glIsEnabled(GL_STENCIL_TEST);
    oldScissor=glIsEnabled(GL_SCISSOR_TEST);
    oldCull=glIsEnabled(GL_CULL_FACE);
    oldClip0=glIsEnabled(GL_CLIP_DISTANCE0);
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&oldDrawFbo);
    glGetIntegerv(GL_READ_FRAMEBUFFER_BINDING,&oldReadFbo);
    glGetIntegerv(GL_VERTEX_ARRAY_BINDING,&oldVao);
    glGetIntegerv(GL_CURRENT_PROGRAM,&oldProgram);
    glGetIntegerv(GL_ACTIVE_TEXTURE,&oldActiveTex);
    glGetIntegerv(GL_TEXTURE_BINDING_2D,&oldBoundTex);
    glGetIntegerv(GL_PACK_ALIGNMENT,&oldPackAlign);
    glGetIntegerv(GL_VIEWPORT,oldViewport);
    glGetFloatv(GL_COLOR_CLEAR_VALUE,oldClearColor);

    vertex=glCreateShader(GL_VERTEX_SHADER);
    fragment=glCreateShader(GL_FRAGMENT_SHADER);
    if(!vertex || !fragment)goto cleanup;
    const GLchar *sourceVs=vs,*sourceFs=fs;
    glShaderSource(vertex,1,&sourceVs,NULL);
    glCompileShader(vertex);
    glGetShaderiv(vertex,GL_COMPILE_STATUS,&ok);
    if(!ok)
    {
        char msg[768]={0};
        glGetShaderInfoLog(vertex,sizeof(msg),NULL,msg);
        Platform_LogWarn("[MODEL GPU QA] vertex shader fail: %s\n",msg);
        goto cleanup;
    }
    glShaderSource(fragment,1,&sourceFs,NULL);
    glCompileShader(fragment);
    glGetShaderiv(fragment,GL_COMPILE_STATUS,&ok);
    if(!ok)
    {
        char msg[768]={0};
        glGetShaderInfoLog(fragment,sizeof(msg),NULL,msg);
        Platform_LogWarn("[MODEL GPU QA] fragment shader fail: %s\n",msg);
        goto cleanup;
    }
    program=glCreateProgram();
    if(!program)goto cleanup;
    glAttachShader(program,vertex);
    glAttachShader(program,fragment);
    glBindAttribLocation(program,0,"a_position");
    glBindAttribLocation(program,2,"a_rgb");
    glBindAttribLocation(program,3,"a_wheel");
    glLinkProgram(program);
    glGetProgramiv(program,GL_LINK_STATUS,&ok);
    if(!ok)
    {
        char msg[768]={0};
        glGetProgramInfoLog(program,sizeof(msg),NULL,msg);
        Platform_LogWarn("[MODEL GPU QA] shader link fail: %s\n",msg);
        goto cleanup;
    }
    shaderLinked=1;

    glActiveTexture(GL_TEXTURE0);
    glGenTextures(1,&color);
    glBindTexture(GL_TEXTURE_2D,color);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,128,128,0,GL_RGBA,GL_UNSIGNED_BYTE,NULL);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glGenFramebuffers(1,&fb);
    glBindFramebuffer(GL_FRAMEBUFFER,fb);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,
                            GL_TEXTURE_2D,color,0);
    if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE)
    {
        Platform_LogWarn("[MODEL GPU QA] hidden FBO not complete\n");
        goto cleanup;
    }

    float lower[3]={1e30f,1e30f,1e30f};
    float upper[3]={-1e30f,-1e30f,-1e30f};
    const struct NativeObjMesh *mesh=entry->mesh;
    for(int i=0;i<mesh->triangleCount;++i)
        for(int v=0;v<3;++v)
            for(int a=0;a<3;++a)
            {
                float k=mesh->triangles[i].v[v].p[a];
                if(k<lower[a])lower[a]=k;
                if(k>upper[a])upper[a]=k;
            }
    GLfloat center[3],scale[3];
    for(int a=0;a<3;++a)
    {
        center[a]=(lower[a]+upper[a])*0.5f;
        scale[a]=2.0f/fmaxf(upper[a]-lower[a],0.001f);
    }
    glViewport(0,0,128,128);
    glDisable(GL_BLEND);
    glDisable(GL_DEPTH_TEST);
    glDisable(GL_STENCIL_TEST);
    glDisable(GL_SCISSOR_TEST);
    glDisable(GL_CULL_FACE);
    glDisable(GL_CLIP_DISTANCE0);
    glClearColor(0,0,0,1);
    glClear(GL_COLOR_BUFFER_BIT);
    glUseProgram(program);
    glUniform3fv(glGetUniformLocation(program,"u_center"),1,center);
    glUniform3fv(glGetUniformLocation(program,"u_range"),1,scale);
    glUniform1f(glGetUniformLocation(program,"u_spin"),0.0f);
    glBindVertexArray(entry->vao);
    glDrawArrays(GL_TRIANGLES,0,entry->residentCount*3);
    glPixelStorei(GL_PACK_ALIGNMENT,1);
    glReadBuffer(GL_COLOR_ATTACHMENT0);
    glReadPixels(0,0,128,128,GL_RGBA,GL_UNSIGNED_BYTE,pixels);
    for(int i=0;i<128*128;++i)
        if(pixels[i*4]>12 || pixels[i*4+1]>12 || pixels[i*4+2]>12)
            ++activePixels;
    glError=(int)glGetError();

cleanup:
    glBindFramebuffer(GL_DRAW_FRAMEBUFFER,(GLuint)oldDrawFbo);
    glBindFramebuffer(GL_READ_FRAMEBUFFER,(GLuint)oldReadFbo);
    glViewport(oldViewport[0],oldViewport[1],oldViewport[2],oldViewport[3]);
    glUseProgram((GLuint)oldProgram);
    glBindVertexArray((GLuint)oldVao);
    glActiveTexture(GL_TEXTURE0);
    glBindTexture(GL_TEXTURE_2D,0);
    if(fb)glDeleteFramebuffers(1,&fb);
    if(color)glDeleteTextures(1,&color);
    if(program)glDeleteProgram(program);
    if(vertex)glDeleteShader(vertex);
    if(fragment)glDeleteShader(fragment);
    glActiveTexture((GLenum)oldActiveTex);
    glBindTexture(GL_TEXTURE_2D,(GLuint)oldBoundTex);
    glPixelStorei(GL_PACK_ALIGNMENT,oldPackAlign);
    glClearColor(oldClearColor[0],oldClearColor[1],oldClearColor[2],oldClearColor[3]);
    if(oldBlend)glEnable(GL_BLEND);else glDisable(GL_BLEND);
    if(oldDepth)glEnable(GL_DEPTH_TEST);else glDisable(GL_DEPTH_TEST);
    if(oldStencil)glEnable(GL_STENCIL_TEST);else glDisable(GL_STENCIL_TEST);
    if(oldScissor)glEnable(GL_SCISSOR_TEST);else glDisable(GL_SCISSOR_TEST);
    if(oldCull)glEnable(GL_CULL_FACE);else glDisable(GL_CULL_FACE);
    if(oldClip0)glEnable(GL_CLIP_DISTANCE0);else glDisable(GL_CLIP_DISTANCE0);
    Platform_Log("[MODEL GPU QA] hidden shader draw shaderLinked=%d meshTris=%d activePixels=%d/16384 glError=0x%x PS1_PIXELS_UNCHANGED=1\n",
        shaderLinked,entry->residentCount,activePixels,(unsigned)glError);
}

''')
patched=raw.replace(anchor,insert+anchor,1)
# Add probe after we uploaded all pending meshes, i.e. render thread
old=e('''    for(int i=0;i<count;++i)
        if(pending[i]!=NULL)
            NativeGpuModelQaUpload(pending[i]);
}''')
new=e('''    for(int i=0;i<count;++i)
        if(pending[i]!=NULL)
            NativeGpuModelQaUpload(pending[i]);
    NativeGpuModelQaDrawShaderProbe();
}''')
assert patched.count(old)==1
patched=patched.replace(old,new,1)
backup=root/'backups'/'gpu_models_shader_probe_20261010'
assert not backup.exists(),'QA backup exists, refuse'
backup.mkdir()
shutil.copy2(p,backup/'native_gpu_model_qa.c.before')
assert (backup/'native_gpu_model_qa.c.before').read_bytes()==raw
p.write_bytes(patched)
print('GPU_MODEL_SHADER_PROBE_PATCH',sha,hashlib.sha256(patched).hexdigest(),flush=True)
