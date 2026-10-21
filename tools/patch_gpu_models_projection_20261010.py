"""Stress-only GPU rigid OBJ transform feedback projection parity probe.
Never alters game pixels or disables PS1 packets. Backup exact originals."""
from pathlib import Path
import hashlib, shutil
R=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
F={
'h':'include/platform/native_gpu_model_qa.h',
'c':'platform/native_gpu_model_qa.c',
'r':'game/RenderBucket/RenderBucket_QueueExecute.c',
}
SHA={
'h':'4220092ae534b1874c097dd61201e4a93507ba5e0f7f9c5d4a047b250fc7a1d3',
'c':'63c16e8b98f4638a49bfc6778471fa10c5f01acc87d7056b9e45a33d10241ef3',
'r':'6da08d8f95d3c19864f6ea006b2547aa5b95afb4bc64e529d26789840e8c9cf7'}
files={k:R/v for k,v in F.items()}
orig={k:p.read_bytes() for k,p in files.items()}
for k,v in orig.items():
 assert hashlib.sha256(v).hexdigest()==SHA[k], f'{k}: source hash changed; refuse edit'
B=R/'backups'/'gpu_models_projection_20261010'
B.mkdir(parents=True,exist_ok=True)
for k,p in files.items():
 target=B/(p.name+'.before')
 if target.exists():
  assert target.read_bytes()==orig[k],str(target)
 else:
  target.write_bytes(orig[k])

def edit(raw,old,new,k):
 eol='\r\n' if b'\r\n' in raw else '\n'
 a=old.replace('\n',eol).encode('utf8')
 b=new.replace('\n',eol).encode('utf8')
 assert raw.count(a)==1,f'{k}: anchor count={raw.count(a)}'
 return raw.replace(a,b,1)
h=orig['h']
h=edit(h,'void NativeGpuModel_StageMesh(const struct NativeObjMesh *mesh);',
'''/* Samples exact existing PS1 rigid-OBJ GTE projections, then compares them
 * to GPU transform feedback from the ALREADY RESIDENT mesh VBO. Debug only. */
struct NativeGpuModelQASample
{
    int vertexIndex;
    float offset[3], scale[3], rot[9], translation[3];
    float h, centerX, centerY;
    int expectedX, expectedY, expectedDepth;
};
int NativeGpuModel_ProjectionQaActive(void);
void NativeGpuModel_StageRigidSample(const struct NativeObjMesh *mesh,
    const struct NativeGpuModelQASample *sample);
void NativeGpuModel_StageMesh(const struct NativeObjMesh *mesh);''','h')
c=orig['c']
c=edit(c,'    float p[3];      /* unscaled authored mesh-space position */','''    float p[3];      /* unscaled authored mesh-space position */
    float renderP[3]; /* original PS1-local rigid OBJ projection coordinates */''','c')
c=edit(c,'static int s_gpuModelQALoggedCap;','''static int s_gpuModelQALoggedCap;
#define MODEL_PROBE_BATCH 12
#define MODEL_PROBE_MAX 144
static struct
{
    const struct NativeObjMesh *mesh;
    struct NativeGpuModelQASample sample;
} s_gpuProjectionSamples[MODEL_PROBE_BATCH];
static int s_gpuProjectionPending;
static int s_gpuProjectionAccepted;
static int s_gpuProjectionCompared;
static double s_gpuProjectionXYErrorSum;
static float s_gpuProjectionMaxXYError;
static int s_gpuProjectionMismatches2Px;
''','c')
c=edit(c,'void NativeGpuModel_StageMesh(const struct NativeObjMesh *mesh)\n{','''int NativeGpuModel_ProjectionQaActive(void)
{
    static int checked,enabled;
    if(!checked)
    {
        FILE *f=fopen("debug/gpu_models_projection_qa.enable","rb");
        enabled=(f!=NULL);
        if(f)fclose(f);
        checked=1;
    }
    return enabled && NativeGpuModelQaEnabled();
}

void NativeGpuModel_StageRigidSample(const struct NativeObjMesh *mesh,
    const struct NativeGpuModelQASample *sample)
{
    if(!mesh || !sample || !NativeGpuModel_ProjectionQaActive())
        return;
    NativeGpuModelQaLock();
    if(s_gpuProjectionPending<MODEL_PROBE_BATCH &&
       s_gpuProjectionAccepted<MODEL_PROBE_MAX)
    {
        s_gpuProjectionSamples[s_gpuProjectionPending].mesh=mesh;
        s_gpuProjectionSamples[s_gpuProjectionPending].sample=*sample;
        ++s_gpuProjectionPending;
        ++s_gpuProjectionAccepted;
    }
    NativeGpuModelQaUnlock();
}

void NativeGpuModel_StageMesh(const struct NativeObjMesh *mesh)\n{''','c')
c=edit(c,'                dst->p[a]=source->p[a];','''                dst->p[a]=source->p[a];
                dst->renderP[a]=source->renderP[a];''','c')
c=edit(c,'        glEnableVertexAttribArray(3);','''        glEnableVertexAttribArray(3);
        glEnableVertexAttribArray(4);''','c')
c=edit(c,'            sizeof(*verts),(void *)offsetof(struct NativeGpuModelQAVertex,wheel));','''            sizeof(*verts),(void *)offsetof(struct NativeGpuModelQAVertex,wheel));
        glVertexAttribPointer(4,3,GL_FLOAT,GL_FALSE,
            sizeof(*verts),(void *)offsetof(struct NativeGpuModelQAVertex,renderP));''','c')
probe=r'''/* Compare the real VBO vertex against the unchanged PS1/GTE projection.
 * Runs in RASTERIZER_DISCARD, never writes the game's framebuffer, and restores
 * GL buffer/VAO/shader/TF state. Rounding differences are diagnosed, not hidden. */
static void NativeGpuModelQaCompareProjections(void)
{
    static GLuint program,vertex,tf;
    static int checked,ready,failed;
    if(!NativeGpuModel_ProjectionQaActive())
        return;
    struct {
        const struct NativeObjMesh *mesh;
        struct NativeGpuModelQASample sample;
    } work[MODEL_PROBE_BATCH];
    int n=0;
    NativeGpuModelQaLock();
    for(int i=0;i<s_gpuProjectionPending;++i)
    {
        work[n].mesh=s_gpuProjectionSamples[i].mesh;
        work[n].sample=s_gpuProjectionSamples[i].sample;
        ++n;
    }
    s_gpuProjectionPending=0;
    NativeGpuModelQaUnlock();
    if(n==0 || failed)return;
    if(!checked)
    {
        checked=1;
        static const char shader[]=
            "#version 140\n"
            "in vec3 a_renderP;\n"
            "uniform vec3 u_offset,u_scale,u_r0,u_r1,u_r2,u_t;\n"
            "uniform vec3 u_projection;\n"
            "out vec4 tf_screen;\n"
            "void main(){\n"
            " vec3 local=trunc(clamp((a_renderP+u_offset)*u_scale,"
            "vec3(-32767.0),vec3(32767.0)));\n"
            " vec3 eye=vec3(dot(local,u_r0),dot(local,u_r1),"
            "dot(local,u_r2))+u_t;\n"
            " float z=max(eye.z,1.0);\n"
            " tf_screen=vec4(u_projection.y+u_projection.x*eye.x/z,"
            "u_projection.z+u_projection.x*eye.y/z,eye.z,1.0);\n"
            " gl_Position=vec4(0,0,0,1);\n"
            "}\n";
        vertex=glCreateShader(GL_VERTEX_SHADER);
        const GLchar *src=shader;
        glShaderSource(vertex,1,&src,NULL);
        glCompileShader(vertex);
        GLint ok=0;
        glGetShaderiv(vertex,GL_COMPILE_STATUS,&ok);
        if(!ok)
        {
            char log[768]={0};
            glGetShaderInfoLog(vertex,sizeof(log),NULL,log);
            Platform_LogWarn("[MODEL GPU QA] projection vertex compile failure: %s\n",log);
            failed=1;return;
        }
        program=glCreateProgram();
        glAttachShader(program,vertex);
        glBindAttribLocation(program,4,"a_renderP");
        const GLchar *varyings[]={"tf_screen"};
        glTransformFeedbackVaryings(program,1,varyings,GL_INTERLEAVED_ATTRIBS);
        glLinkProgram(program);
        glGetProgramiv(program,GL_LINK_STATUS,&ok);
        if(!ok)
        {
            char log[768]={0};
            glGetProgramInfoLog(program,sizeof(log),NULL,log);
            Platform_LogWarn("[MODEL GPU QA] projection link failure: %s\n",log);
            failed=1;return;
        }
        glGenBuffers(1,&tf);
        if(!tf){failed=1;return;}
        ready=1;
        Platform_Log("[MODEL GPU QA] projection transform feedback ready GPU=ON, PS1_PIXELS_UNCHANGED=1\n");
    }
    if(!ready)return;
    GLint prevProgram=0,prevVao=0,prevTf=0,prevTfIndexed=0;
    GLboolean oldDiscard=glIsEnabled(GL_RASTERIZER_DISCARD);
    glGetIntegerv(GL_CURRENT_PROGRAM,&prevProgram);
    glGetIntegerv(GL_VERTEX_ARRAY_BINDING,&prevVao);
    glGetIntegerv(GL_TRANSFORM_FEEDBACK_BUFFER_BINDING,&prevTf);
    glGetIntegeri_v(GL_TRANSFORM_FEEDBACK_BUFFER_BINDING,0,&prevTfIndexed);
    glBindBuffer(GL_TRANSFORM_FEEDBACK_BUFFER,tf);
    glBufferData(GL_TRANSFORM_FEEDBACK_BUFFER,
        MODEL_PROBE_BATCH*4*sizeof(float),NULL,GL_STREAM_READ);
    glBindBufferBase(GL_TRANSFORM_FEEDBACK_BUFFER,0,tf);
    glUseProgram(program);
    glEnable(GL_RASTERIZER_DISCARD);
    int drawCount=0;
    struct NativeGpuModelQASample sampled[MODEL_PROBE_BATCH];
    glBeginTransformFeedback(GL_POINTS);
    for(int i=0;i<n;++i)
    {
        struct NativeGpuModelQAEntry *e=NativeGpuModelQaFind(work[i].mesh);
        const struct NativeGpuModelQASample *s=&work[i].sample;
        if(!e || !e->vao || e->triangleSource!=work[i].mesh->triangles ||
           s->vertexIndex<0 || s->vertexIndex>=e->residentCount*3)
            continue;
        glUniform3fv(glGetUniformLocation(program,"u_offset"),1,s->offset);
        glUniform3fv(glGetUniformLocation(program,"u_scale"),1,s->scale);
        glUniform3fv(glGetUniformLocation(program,"u_r0"),1,&s->rot[0]);
        glUniform3fv(glGetUniformLocation(program,"u_r1"),1,&s->rot[3]);
        glUniform3fv(glGetUniformLocation(program,"u_r2"),1,&s->rot[6]);
        glUniform3fv(glGetUniformLocation(program,"u_t"),1,s->translation);
        glUniform3f(glGetUniformLocation(program,"u_projection"),
            s->h,s->centerX,s->centerY);
        glBindVertexArray(e->vao);
        glDrawArrays(GL_POINTS,s->vertexIndex,1);
        sampled[drawCount++]=*s;
    }
    glEndTransformFeedback();
    float result[MODEL_PROBE_BATCH*4]={0};
    if(drawCount>0)
        glGetBufferSubData(GL_TRANSFORM_FEEDBACK_BUFFER,0,
            drawCount*4*sizeof(float),result);
    GLenum err=glGetError();
    glBindBufferBase(GL_TRANSFORM_FEEDBACK_BUFFER,0,(GLuint)prevTfIndexed);
    glBindBuffer(GL_TRANSFORM_FEEDBACK_BUFFER,(GLuint)prevTf);
    glBindVertexArray((GLuint)prevVao);
    glUseProgram((GLuint)prevProgram);
    if(!oldDiscard)glDisable(GL_RASTERIZER_DISCARD);
    if(err!=GL_NO_ERROR)
    {
        Platform_LogWarn("[MODEL GPU QA] projection TF failed gl=0x%x after=%d\n",
                         (unsigned)err,drawCount);
        failed=1;return;
    }
    for(int i=0;i<drawCount;++i)
    {
        float dx=fabsf(result[i*4]-sampled[i].expectedX);
        float dy=fabsf(result[i*4+1]-sampled[i].expectedY);
        float maxerr=fmaxf(dx,dy);
        s_gpuProjectionXYErrorSum+=(double)(dx+dy)*0.5;
        if(maxerr>s_gpuProjectionMaxXYError)s_gpuProjectionMaxXYError=maxerr;
        if(maxerr>2.0f)++s_gpuProjectionMismatches2Px;
        ++s_gpuProjectionCompared;
        if(s_gpuProjectionCompared<=8)
            Platform_Log("[MODEL GPU QA] sample=%d gpuXY=(%.3f,%.3f) ps1XY=(%d,%d) gpuDepth=%.3f ps1Depth=%d\n",
                s_gpuProjectionCompared,result[i*4],result[i*4+1],
                sampled[i].expectedX,sampled[i].expectedY,
                result[i*4+2],sampled[i].expectedDepth);
    }
    if(s_gpuProjectionCompared>=MODEL_PROBE_MAX &&
       s_gpuProjectionCompared-drawCount<MODEL_PROBE_MAX)
        Platform_Log("[MODEL GPU QA] projection QA samples=%d meanPixelError=%.3f maxPixelError=%.3f >2px=%d PS1_PIXELS_UNCHANGED=1\n",
            s_gpuProjectionCompared,
            s_gpuProjectionXYErrorSum/s_gpuProjectionCompared,
            s_gpuProjectionMaxXYError,s_gpuProjectionMismatches2Px);
}
'''
c=edit(c,'void NativeGpuModel_FlushStaged(void)\n{',probe+'\nvoid NativeGpuModel_FlushStaged(void)\n{','c')
c=edit(c,'    NativeGpuModelQaDrawShaderProbe();\n}', '''    NativeGpuModelQaDrawShaderProbe();
    NativeGpuModelQaCompareProjections();
}''','c')
c=edit(c,'void NativeGpuModel_StageMesh(const struct NativeObjMesh *mesh) {(void)mesh;}',
'''int NativeGpuModel_ProjectionQaActive(void) {return 0;}
void NativeGpuModel_StageRigidSample(const struct NativeObjMesh *mesh,
    const struct NativeGpuModelQASample *sample) {(void)mesh;(void)sample;}
void NativeGpuModel_StageMesh(const struct NativeObjMesh *mesh) {(void)mesh;}''','c')
r=orig['r']
r=edit(r,'    const MATRIX *mvp = &ctx->idpp->mvp;',
'''    const MATRIX *mvp = &ctx->idpp->mvp;
#if defined(CTR_NATIVE)
    const int gpuProjectionProbe=ctx->pb &&
        NativeGpuModel_ProjectionQaActive();
#endif''','r')
r=edit(r,'''                        if (!NativeGTE_GetCurrentSubpixelFixed(
                                2, &cached->x16, &cached->y16))
                        {
                            cached->x16 = (s32)(s16)cached->sxy * 65536;
                            cached->y16 = (s32)(s16)(cached->sxy >> 16) * 65536;
                        }
                    }

                    projectedCacheEntry[j] = cached;''',
'''                        if (!NativeGTE_GetCurrentSubpixelFixed(
                                2, &cached->x16, &cached->y16))
                        {
                            cached->x16 = (s32)(s16)cached->sxy * 65536;
                            cached->y16 = (s32)(s16)(cached->sxy >> 16) * 65536;
                        }
                        if (gpuProjectionProbe && !isCustomTrack &&
                            cached->depth>=16 && cached->depth<65000)
                        {
                            struct NativeGpuModelQASample qs={0};
                            qs.vertexIndex=i*3+j;
                            for(int a=0;a<3;++a)
                            {
                                qs.offset[a]=drawOffsetScaled[a];
                                qs.scale[a]=attachedScale[a];
                                qs.translation[a]=(float)mvp->t[a];
                                for(int z=0;z<3;++z)
                                    qs.rot[a*3+z]=(float)mvp->m[a][z]/4096.0f;
                            }
                            qs.h=(float)ctx->pb->distanceToScreen_PREV;
                            qs.centerX=(float)(ctx->pb->rect.w>>1);
                            qs.centerY=(float)(ctx->pb->rect.h>>1);
                            qs.expectedX=(s16)cached->sxy;
                            qs.expectedY=(s16)(cached->sxy>>16);
                            qs.expectedDepth=(int)cached->depth;
                            NativeGpuModel_StageRigidSample(mesh,&qs);
                        }
                    }

                    projectedCacheEntry[j] = cached;''','r')
for k,new in [('h',h),('c',c),('r',r)]:
 files[k].write_bytes(new)
 print('PATCHED',F[k],len(new),hashlib.sha256(new).hexdigest(),flush=True)
print('BACKUP',str(B),flush=True)
