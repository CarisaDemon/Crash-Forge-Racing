from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
path=root/'game'/'226'/'226_00_DrawLevelOvr1P.c'
backup=root/'backups'/'projection_partial_20261009'
backup.mkdir(exist_ok=True,parents=True)
data=path.read_bytes()
bp=backup/'226_00_DrawLevelOvr1P.c.original'
if not bp.exists():bp.write_bytes(data)
assert bp.read_bytes()==data,'Source was edited by a concurrent task'
text=data.decode('utf8').replace('\r\n','\n')
anchor='''\t\tDrawLevelOvr1P_ProjectionCacheRecordQuery(3, cacheHit ? 3 : 0);
\t\tif (cacheHit)'''
assert text.count(anchor)==2
replacement=r'''\t\t/* A/B-safe improvement: when 1 or 2 of 3 vertices are cached
\t\t * project only the misses with RTPS rather than recomputing all three.
\t\t * The old complete-triple cache/PS1 RTPT path is preserved by a marker
\t\t * debug/level_projection_cache_partial.disable.
\t\t *
\t\t * Rendered quadblock projection (unlike list visibility) doesn't
\t\t * inspect the outgoing GTE FIFO/FLAG; the preexisting full-hit path
\t\t * already bypasses these side effects. The exact same GTE transform
\t\t * is used for misses, and the copied subpixel metadata is identical.
\t\t */
\t\tif (!cacheHit && sDrawLevelOvr1PProjectionCacheEnabled)
\t\t{
\t\t\tstatic int checked, enabled=1;
\t\t\tif (!checked)
\t\t\t{
\t\t\t\tFILE *marker=fopen("debug/level_projection_cache_partial.disable", "rb");
\t\t\t\tif (marker) { enabled=0; fclose(marker); }
\t\t\t\tchecked=1;
\t\t\t}
\t\t\tif (enabled)
\t\t\t{
\t\t\t\tconst struct LevVertex *v[3]={vertex0,vertex1,vertex2};
\t\t\t\tconst int ids[3]={index0,index1,index2};
\t\t\t\tu32 *depth[3]={&depth0,&depth1,&depth2};
\t\t\t\tint reused=0;
\t\t\t\tfor (int i=0; i<3; ++i)
\t\t\t\t\treused+=DrawLevelOvr1P_ProjectionCacheHas(v[i]);
\t\t\t\tif (reused)
\t\t\t\t{
\t\t\t\t\tDrawLevelOvr1P_ProjectionCacheRecordQuery(3,(u32)reused);
\t\t\t\t\tfor (int i=0; i<3; ++i)
\t\t\t\t\t{
\t\t\t\t\t\tstruct DrawLevelOvr1PScratchVertex *dst=&projected[ids[i]];
\t\t\t\t\t\tif (!DrawLevelOvr1P_ProjectionCacheLoad(v[i],dst,depth[i]))
\t\t\t\t\t\t{
\t\t\t\t\t\t\tCTR_GteLoadSVec3V0(&v[i]->pos);
\t\t\t\t\t\t\tgte_rtps();
\t\t\t\t\t\t\tCTR_GteStoreSXY2(&dst->posScreen[0]);
\t\t\t\t\t\t\t*depth[i]=(u32)MFC2(19);
\t\t\t\t\t\t\tDrawLevelOvr1P_ProjectionCacheStore(v[i],dst,*depth[i]);
\t\t\t\t\t\t}
\t\t\t\t\t\tDrawLevelOvr1P_SetProjectedDepth(dst,*depth[i],DRAW_LEVEL_OVR1P_CLIP_BYTES_RENDERED);
\t\t\t\t\t}
\t\t\t\t\treturn;
\t\t\t\t}
\t\t\t}
\t\t}
\t\tDrawLevelOvr1P_ProjectionCacheRecordQuery(3, cacheHit ? 3 : 0);
\t\tif (cacheHit)'''.replace('\\t','\t')
text=anchor.join(text.rsplit(anchor,1)[:1]+[replacement+text.rsplit(anchor,1)[1]])
path.write_bytes(text.replace('\n','\r\n').encode('utf8'))
print('PATCHED_RENDERED_GRID_PARTIAL_HIT',path)
print('BACKUP_SHA256',hashlib.sha256(data).hexdigest())
print('NEW_SHA256',hashlib.sha256(path.read_bytes()).hexdigest())
print('DEFAULT_RETAIL_UNCHANGED_without_level_projection_cache.enable')
