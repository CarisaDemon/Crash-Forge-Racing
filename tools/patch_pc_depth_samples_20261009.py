from pathlib import Path
import hashlib
r=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
pc=r/'platform'/'native_level_pc.c'
gpu=r/'platform'/'native_gpu.c'
bak=r/'backups'/'pc_gpu_depth_sample_20261009'
bak.mkdir(parents=True,exist_ok=True)
t={}
for p in (pc,gpu):
 data=p.read_bytes()
 b=bak/(p.name+'.before')
 if not b.exists():b.write_bytes(data)
 assert b.read_bytes()==data,('Concurrent source edit',p)
 t[p]=data.decode('utf8').replace('\r\n','\n')
def sub(path,old,new):
 s=t[path]; n=s.count(old)
 assert n==1,(path.name,n,old[:140])
 t[path]=s.replace(old,new,1)
sub(pc,'''	previewFrameCount++;
	if ((previewFrameCount%300u)==0)''',
'''	/* One-time depth probe after native world draw, at 3 screen locations.
	 * This reads ONLY the game's own GPU backbuffer, never the desktop.
	 * GL readback is slow: diagnostic only, under explicit interop marker. */
	if(depthInteropQA && availableDepth>0)
	{
		static int depthSampled;
		if(!depthSampled && pc->queueCount>=32)
		{
			GLint viewport[4]={0,0,0,0};
			glGetIntegerv(GL_VIEWPORT,viewport);
			const float xFrac[4]={0.5f,0.5f,0.3f,0.7f};
			const float yFrac[4]={0.20f,0.35f,0.20f,0.20f};
			for(int si=0;si<4;++si)
			{
				const int sx=viewport[0]+(int)(xFrac[si]*viewport[2]);
				const int sy=viewport[1]+(int)(yFrac[si]*viewport[3]);
				GLfloat z=0.0f;
				glReadPixels(sx,sy,1,1,GL_DEPTH_COMPONENT,GL_FLOAT,&z);
				Platform_Log("[LEVEL PC GPU] SZ probe normalizedX=%.2f normalizedY=%.2f worldDepth=%.6f worldSZ=%.1f glError=0x%x\\n",
					xFrac[si],yFrac[si],(double)z,(double)z*65535.0,(unsigned)glGetError());
			}
			depthSampled=1;
		}
	}
	previewFrameCount++;
	if ((previewFrameCount%300u)==0)''')
sub(gpu,'''	NativeRenderer_SetExperimentalDepthEligible(
		NativeRenderer_GetExperimentalZBuffer() &&''',
'''	/* Audit native SZ comparability against GPU terrain on a few model
	 * triangles around the bottom middle of the screen. */
	if (NativeGpu_LevelPCDepthInteropStressEnabled() &&
	    drawOnScreen && split->blendMode==BM_NONE &&
	    split->numVerts>=3)
	{
		static int sampleCount;
		if (sampleCount<22)
		{
			u32 end=split->startVertex+split->numVerts;
			if(end>(u32)s_gpu.vertexIndex)end=(u32)s_gpu.vertexIndex;
			for(u32 i=split->startVertex;i+2<end;i+=3)
			{
				const GrVertex *a=&s_gpu.vertexBuffer[i];
				const GrVertex *b=&s_gpu.vertexBuffer[i+1];
				const GrVertex *c=&s_gpu.vertexBuffer[i+2];
				float mx=((float)a->x+b->x+c->x)/3.0f;
				float my=((float)a->y+b->y+c->y)/3.0f;
				if(mx>=115.f && mx<=210.f && my>=120.f && my<=225.f &&
				    a->depth>0 && b->depth>0 && c->depth>0)
				{
					Platform_Log("[LEVEL PC GPU] PS1 SZ sample x=%.1f y=%.1f depth=%u,%u,%u nativeCandidate=%d texFmt=%d\n",
						mx,my,(unsigned)a->depth,(unsigned)b->depth,(unsigned)c->depth,
						(int)split->nativeDepthCandidate,(int)split->texFormat);
					if(++sampleCount>=22)break;
				}
			}
		}
	}
	NativeRenderer_SetExperimentalDepthEligible(
		NativeRenderer_GetExperimentalZBuffer() &&''')
for p in (pc,gpu):
 out=t[p].replace('\n','\r\n').encode('utf8')
 p.write_bytes(out)
 print('PROBE_PATCHED',p.name,'SHA256',hashlib.sha256(out).hexdigest())
print('PROBE_STRESS_ONLY no gameplay change')
