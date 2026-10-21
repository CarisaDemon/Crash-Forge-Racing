from pathlib import Path
import hashlib
r=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
nr=r/'platform'/'native_renderer.c'
pc=r/'platform'/'native_level_pc.c'
bk=r/'backups'/'pc_gpu_cull_series_20261009'
bk.mkdir(parents=True,exist_ok=True)
S={}
for p in (nr,pc):
 raw=p.read_bytes();b=bk/(p.name+'.before')
 if not b.exists():b.write_bytes(raw)
 assert b.read_bytes()==raw,'Concurrent edits for '+str(p)
 S[p]=raw.decode('utf8').replace('\r\n','\n')
def sub(path,a,b):
 s=S[path]
 assert s.count(a)==1,(path.name,s.count(a),a[:110])
 S[path]=s.replace(a,b,1)
sub(nr,'''static int checked=0,enabled=0,written=0,seen=0;
	if (!checked)
	{
		FILE *f=fopen("debug/level_pc_snapshot.enable","rb");
		enabled=f!=NULL;
		if(f) fclose(f);
		checked=1;
		Platform_Log("[LEVEL PC GPU] screenshot QA marker=%d presentViewport=%dx%d\\n",
			enabled,s_presentViewport.w,s_presentViewport.h);
	}
	if (!enabled || written || !NativePerf_IsStressTestMeasuring())
		return 0;
	if (++seen < 240) return 0;
	written=1;
	return 1;''',
'''static int checked=0,enabled=0,series=0,written=0,seen=0;
	if (!checked)
	{
		FILE *f=fopen("debug/level_pc_snapshot.enable","rb");
		enabled=f!=NULL;
		if(f) fclose(f);
		f=fopen("debug/level_pc_snapshot_series.enable","rb");
		series=f!=NULL;
		if(f) fclose(f);
		checked=1;
		Platform_Log("[LEVEL PC GPU] screenshot QA marker=%d series=%d presentViewport=%dx%d\\n",
			enabled,series,s_presentViewport.w,s_presentViewport.h);
	}
	if (!enabled || !NativePerf_IsStressTestMeasuring())
		return 0;
	++seen;
	if(series)
	{
		switch(seen)
		{
		case 240:case 800:case 1500:case 2500:case 3800:
			return seen;
		default:return 0;
		}
	}
	if(written || seen<240)return 0;
	written=1;
	return 1;''')
sub(nr,'''	const int pcSnapshot=NativeRenderer_LevelPCShouldCaptureSnapshot();
	if (pcSnapshot)
		NativeRenderer_CaptureGameViewportPPM("debug/level_pc_snapshot_before.ppm");''',
'''	const int pcSnapshot=NativeRenderer_LevelPCShouldCaptureSnapshot();
	if (pcSnapshot)
	{
		char path[128];
		if (pcSnapshot==1)
			NativeRenderer_CaptureGameViewportPPM("debug/level_pc_snapshot_before.ppm");
		else
		{
			snprintf(path,sizeof(path),"debug/level_pc_series_before_%04d.ppm",pcSnapshot);
			NativeRenderer_CaptureGameViewportPPM(path);
		}
	}''')
sub(nr,'''	if (pcSnapshot)
		NativeRenderer_CaptureGameViewportPPM("debug/level_pc_snapshot_after.ppm");''',
'''	if (pcSnapshot)
	{
		char path[128];
		if (pcSnapshot==1)
			NativeRenderer_CaptureGameViewportPPM("debug/level_pc_snapshot_after.ppm");
		else
		{
			snprintf(path,sizeof(path),"debug/level_pc_series_after_%04d.ppm",pcSnapshot);
			NativeRenderer_CaptureGameViewportPPM(path);
		}
	}''')
# Culling mode 1=CCW front; 2=CW front. Disabled unless stress+depth preview marker.
sub(pc,'''static int NativeRenderer_LevelPCStressDepthQA(void)
{''',
'''/* Opt-in GL triangle winding checks, no production impact. */
static int NativeRenderer_LevelPCStressCullModeQA(void)
{
	static int checked,mode;
	if(!checked)
	{
		FILE *f=fopen("debug/level_pc_gpu_face_cull_stress.txt","rb");
		if(f)
		{
			int value=0;
			if(fscanf(f,"%d",&value)==1 && value>=0 && value<=2)
				mode=value;
			fclose(f);
		}
		checked=1;
	}
	return (NativePerf_IsStressTestMeasuring() ? mode : 0);
}
static int NativeRenderer_LevelPCStressDepthQA(void)
{''')
sub(pc,'''	const int nativeDepthQA=NativeRenderer_LevelPCStressDepthQA();
	int depthAttachmentAdded=0;''',
'''	const int nativeDepthQA=NativeRenderer_LevelPCStressDepthQA();
	const int faceCullQA=nativeDepthQA ? NativeRenderer_LevelPCStressCullModeQA() : 0;
	GLint oldCullFaceMode=GL_BACK,oldFrontFace=GL_CCW;
	int depthAttachmentAdded=0;''')
sub(pc,'''	GLboolean wasCull=glIsEnabled(GL_CULL_FACE);
	GLboolean wasScissor=glIsEnabled(GL_SCISSOR_TEST);''',
'''	GLboolean wasCull=glIsEnabled(GL_CULL_FACE);
	GLboolean wasScissor=glIsEnabled(GL_SCISSOR_TEST);
	if(faceCullQA)
	{
		glGetIntegerv(GL_CULL_FACE_MODE,&oldCullFaceMode);
		glGetIntegerv(GL_FRONT_FACE,&oldFrontFace);
	}''')
sub(pc,'''	glDisable(GL_CULL_FACE);
	glDisable(GL_SCISSOR_TEST);
	glEnable(GL_BLEND);''',
'''	if(faceCullQA)
	{
		glEnable(GL_CULL_FACE);
		glCullFace(GL_BACK);
		glFrontFace(faceCullQA==1?GL_CCW:GL_CW);
		static int logged;
		if(!logged)
		{
			Platform_Log("[LEVEL PC GPU] stress face-cull GL_FRONT_FACE=%s\\n",
				faceCullQA==1?"CCW":"CW");
			logged=1;
		}
	}
	else glDisable(GL_CULL_FACE);
	glDisable(GL_SCISSOR_TEST);
	glEnable(GL_BLEND);''')
sub(pc,'''	if(wasClip0)glEnable(GL_CLIP_DISTANCE0);else glDisable(GL_CLIP_DISTANCE0);
	if(wasCull)glEnable(GL_CULL_FACE);else glDisable(GL_CULL_FACE);''',
'''	if(wasClip0)glEnable(GL_CLIP_DISTANCE0);else glDisable(GL_CLIP_DISTANCE0);
	if(faceCullQA)
	{
		glCullFace((GLenum)oldCullFaceMode);
		glFrontFace((GLenum)oldFrontFace);
	}
	if(wasCull)glEnable(GL_CULL_FACE);else glDisable(GL_CULL_FACE);''')
for p in (nr,pc):
 data=S[p].replace('\n','\r\n').encode('utf8')
 p.write_bytes(data)
 print('QA_PATCHED',p.name,'SHA256',hashlib.sha256(data).hexdigest())
print('MARKERS(debug)=level_pc_snapshot_series.enable and level_pc_gpu_face_cull_stress.txt')
