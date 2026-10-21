from pathlib import Path
import hashlib
r=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
p=r/'platform'/'native_gpu.c'
bk=r/'backups'/'pc_gpu_early_draw_stress_20261009'
bk.mkdir(exist_ok=True,parents=True)
raw=p.read_bytes()
out=bk/'native_gpu.c.before'
if not out.exists():out.write_bytes(raw)
assert out.read_bytes()==raw,'Concurrent native GPU change detected; refuse overwrite'
s=raw.decode('utf8').replace('\r\n','\n')
old='''\t// next code ideally should be called before EndScene
\tNativeRenderer_UpdateVertexBuffer(s_gpu.vertexBuffer, s_gpu.vertexIndex);'''
new='''\t/* Stress-only native terrain ordering experiment:
\t * draw the GPU-resident track before drawing PS1 OT split primitives,
\t * rather than after characters in NativeRenderer_EndScene.
\t * This intentionally lets karts/HUD draw on top of the track, but still
\t * needs full depth interop for correct wall/kart occlusion.
\t * Default path unchanged unless explicitly enabled and measured.
\t */
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
\t{
\t\tstatic int nativeEarlyChecked, nativeEarlyEnabled, logged;
\t\tif (!nativeEarlyChecked)
\t\t{
\t\t\tFILE *f=fopen("debug/level_pc_gpu_draw_early_stress.enable","rb");
\t\t\tnativeEarlyEnabled=(f!=NULL);
\t\t\tif(f)fclose(f);
\t\t\tnativeEarlyChecked=1;
\t\t}
\t\tif(nativeEarlyEnabled && NativePerf_IsStressTestMeasuring())
\t\t{
\t\t\tif(!logged)
\t\t\t{
\t\t\t\tPlatform_Log("[LEVEL PC GPU] STRESS ONLY: draw resident terrain BEFORE PS1 splits\\\\n");
\t\t\t\tlogged=1;
\t\t\t}
\t\t\tNativeRenderer_LevelPCDrawQueued();
\t\t}
\t}
#endif
\t// next code ideally should be called before EndScene
\tNativeRenderer_UpdateVertexBuffer(s_gpu.vertexBuffer, s_gpu.vertexIndex);'''
assert s.count(old)==1
s=s.replace(old,new.replace('\\\\n','\\n'),1)
p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('PC_EARLY_DRAW_QA_PATCHED',p)
print('PREVIOUS_SHA',hashlib.sha256(raw).hexdigest())
print('NEW_SHA',hashlib.sha256(p.read_bytes()).hexdigest())
print('CONTROL debug/level_pc_gpu_draw_early_stress.enable, default OFF, stress measurement ONLY')
