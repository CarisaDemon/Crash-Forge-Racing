from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
pc=root/'platform'/'native_level_pc.c'
src=root/'game'/'226'/'226_00_DrawLevelOvr1P.c'
bak=root/'backups'/'pc_gpu_bypass_benchmark_20261009'
bak.mkdir(parents=True,exist_ok=True)
T={}
for p in (pc,src):
    b=p.read_bytes()
    dest=bak/(p.name+'.before')
    if not dest.exists():dest.write_bytes(b)
    assert dest.read_bytes()==b,('Unexpected concurrent source changes',p)
    T[p]=b.decode('utf8').replace('\r\n','\n')
def patch(p,old,new,match=1):
    x=T[p]
    n=x.count(old)
    assert n==match,(str(p),n,old[:100])
    T[p]=x.replace(old,new,1)
# Native world-space mesh visible queue O(1) de-dup (no more linear search of 200-500 blocks)
patch(pc,'\tu8 *faceType; /* block index * 4 + face index; 0..2 or 255 disabled */',
'''	u8 *faceType; /* block index * 4 + face index; 0..2 or 255 disabled */
	u32 *queueStamp; /* index -> last frame's stamp, allocated once per level */
	u32 queueGeneration;''')
patch(pc,'''\tfree(s_nativeLevelPC.faceType);
\tmemset(&s_nativeLevelPC, 0, sizeof(s_nativeLevelPC));''',
'''\tfree(s_nativeLevelPC.faceType);
\tfree(s_nativeLevelPC.queueStamp);
\tmemset(&s_nativeLevelPC, 0, sizeof(s_nativeLevelPC));''')
patch(pc,'''\tfree(s_nativeLevelPC.faceType);
\ts_nativeLevelPC.faceType = NULL;
\ts_nativeLevelPC.queueCount = 0;''',
'''\tfree(s_nativeLevelPC.faceType);
\tfree(s_nativeLevelPC.queueStamp);
\ts_nativeLevelPC.faceType = NULL;
\ts_nativeLevelPC.queueStamp = NULL;
\ts_nativeLevelPC.queueGeneration = 1;
\ts_nativeLevelPC.queueCount = 0;''')
patch(pc,'''\tmemcpy(s_nativeLevelPC.faceType, faceTypes, (size_t)blockCount * 4u);
\ts_nativeLevelPC.meshKey = meshKey;''',
'''\tmemcpy(s_nativeLevelPC.faceType, faceTypes, (size_t)blockCount * 4u);
\ts_nativeLevelPC.queueStamp = (u32 *)calloc((size_t)blockCount, sizeof(u32));
\ts_nativeLevelPC.meshKey = meshKey;''')
patch(pc,'''\tpc->queueCount = 0;
\tif (!pc->valid || !NativeRenderer_LevelPCEnabled() ||''',
'''\tpc->queueCount = 0;
\tif (++pc->queueGeneration == 0)
\t{
\t\tif (pc->queueStamp)
\t\t\tmemset(pc->queueStamp,0,(size_t)pc->blockCount*sizeof(u32));
\t\tpc->queueGeneration=1;
\t}
\tif (!pc->valid || !NativeRenderer_LevelPCEnabled() ||''')
patch(pc,'''	/* The preview overlay is intentionally small. Main render remains retail.
	 * Only a few selected visible blocks are needed to compare projection. */
	for (int i = 0; i < pc->queueCount; ++i)
	{
		if (pc->queued[i] == blockIndex) return 1;
	}
	if (pc->queueCount >= NATIVE_LEVEL_PC_MAX_QUEUED)
		return 0;
	pc->queued[pc->queueCount++] = blockIndex;
	return 1;''',
'''	/* O(1) duplicate filtering for BSP-visible native blocks.
	 * On allocation failure retain the safe linear fallback. */
	if (pc->queueStamp)
	{
		if (pc->queueStamp[blockIndex] == pc->queueGeneration)
			return 1;
	}
	else
	{
		for (int i = 0; i < pc->queueCount; ++i)
			if (pc->queued[i] == blockIndex) return 1;
	}
	if (pc->queueCount >= NATIVE_LEVEL_PC_MAX_QUEUED)
		return 0; /* Caller MUST retain legacy PS1 rendering. */
	if (pc->queueStamp)
		pc->queueStamp[blockIndex] = pc->queueGeneration;
	pc->queued[pc->queueCount++] = blockIndex;
	return 1;''')
# Test-only role mask:
anchor='''static u32 DrawLevelOvr1P_GetBspListReserve(int role)
{'''
block='''#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
/* Test-only native GPU terrain bypass. Numeric marker:
 * debug/level_pc_gpu_replace_stress.txt
 * 1=DYNAMIC, 2=GROUND_4X1, 3=both. Other buckets retain retail PS1.
 * Requires the native material shader opt-in and an ACTIVE 8-bot stress
 * measurement. Never run this bypass during player gameplay.
 * When the queue is full/unavailable ALWAYS fall back to retail packets. */
static int DrawLevelOvr1P_NativeGpuBypassRole(const struct mesh_info *mesh, int role)
{
	static int checked=0,mode=0;
	if (!checked)
	{
		FILE *f=fopen("debug/level_pc_gpu_replace_stress.txt","rb");
		if (f)
		{
			int parsed=0;
			if (fscanf(f,"%d",&parsed)==1 && parsed>=0 && parsed<=3)
				mode=parsed;
			fclose(f);
		}
		checked=1;
		if (mode)
			Platform_Log("[LEVEL PC GPU] stress-only PS1 terrain bypass mask=%d\\n",mode);
	}
	if (!mode || !NativePerf_IsStressTestMeasuring() ||
	    !NativeRenderer_LevelPCEnabled() || mesh==NULL ||
	    mesh->ptrQuadBlockArray==NULL)
		return 0;
	switch (role)
	{
	case DRAW_LEVEL_OVR1P_BUCKET_DYNAMIC_LIST:
	case DRAW_LEVEL_OVR1P_BUCKET_DYNAMIC_RENDERED:
		return (mode & 1)!=0;
	case DRAW_LEVEL_OVR1P_BUCKET_4X1_LIST:
	case DRAW_LEVEL_OVR1P_BUCKET_4X1_RENDERED:
		return (mode & 2)!=0;
	default:
		return 0;
	}
}
static int DrawLevelOvr1P_NativeGpuBypassTryQueue(
	const struct mesh_info *mesh,const struct QuadBlock *block)
{
	if (block < mesh->ptrQuadBlockArray || 
	    block >= mesh->ptrQuadBlockArray + mesh->numQuadBlock)
		return 0;
	return NativeRenderer_LevelPCQueueBlock(
		mesh->ptrQuadBlockArray,(int)(block - mesh->ptrQuadBlockArray));
}
#endif

'''
patch(src,anchor,block+anchor)
# Insert into non-water render list just after if block=NULL returns
anchor='''\t\tif (block == NULL)
\t\t{
\t\t\treturn 1;
\t\t}

\t\tDrawLevelOvr1P_ProjectRenderedGrid(vertices, block, projected, DRAW_LEVEL_OVR1P_PROJECTED_SOURCE_POS_FLAGS, slotMode);'''
replacement='''\t\tif (block == NULL)
\t\t{
\t\t\treturn 1;
\t\t}
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
\t\tif (DrawLevelOvr1P_NativeGpuBypassRole(mesh, role) &&
\t\t    DrawLevelOvr1P_NativeGpuBypassTryQueue(mesh,block))
\t\t{
\t\t\trenderedList++;
\t\t\tcontinue;
\t\t}
#endif
\t\tDrawLevelOvr1P_ProjectRenderedGrid(vertices, block, projected, DRAW_LEVEL_OVR1P_PROJECTED_SOURCE_POS_FLAGS, slotMode);'''
patch(src,anchor,replacement)
# Insert into accelerated stress visibility test only; avoid touching regular mode.
anchor='''\t\t\t\t{
\t\t\t\t\tif (!DrawLevelOvr1P_HasBucketPrimReserve(primMem, reserve))
\t\t\t\t\t\treturn 0;
\t\t\t\t\tif (!DrawLevelOvr1P_EmitBspListQuadBlock(pb, primMem, mesh, block, role))
\t\t\t\t\t\treturn 0;
\t\t\t\t}
\t\t\t}
\t\t\telse'''
replacement='''\t\t\t\t{
\t\t\t\t\tif (!(DrawLevelOvr1P_NativeGpuBypassRole(mesh, role) &&
\t\t\t\t\t      DrawLevelOvr1P_NativeGpuBypassTryQueue(mesh,block)))
\t\t\t\t\t{
\t\t\t\t\t\tif (!DrawLevelOvr1P_HasBucketPrimReserve(primMem, reserve))
\t\t\t\t\t\t\treturn 0;
\t\t\t\t\t\tif (!DrawLevelOvr1P_EmitBspListQuadBlock(pb, primMem, mesh, block, role))
\t\t\t\t\t\t\treturn 0;
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t\telse'''
patch(src,anchor,replacement)
for p in (pc,src):
    p.write_bytes(T[p].replace('\n','\r\n').encode('utf8'))
    print('UPDATED',p.name,'SHA256',hashlib.sha256(p.read_bytes()).hexdigest())
print('EXPERIMENT_READY, default full retail unchanged, only stress with BOTH marker and material preview')
