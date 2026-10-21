from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
gte=root/'platform'/'native_gte_core.c'
rest=root/'backups'/'gte_compact_tables_20261009'/'native_gte_core.c.original'
bdir=root/'backups'/'scissor_cache_trial_20261009'
bdir.mkdir(exist_ok=True,parents=True)
cur=gte.read_bytes()
assert hashlib.sha256(cur).hexdigest()=='fa6cb06e29109dfaa43c22dc25eac1f325ab37de531b1ba11e697addfeb0b36a', 'Unexpected GTE source contents, do not rollback!'
(bdir/'native_gte_core.c.compact14').write_bytes(cur)
gte.write_bytes(rest.read_bytes())
print('GTE_RESTORED_ORIGINAL_16BIT',hashlib.sha256(gte.read_bytes()).hexdigest())
p=root/'platform'/'native_renderer.c'
raw=p.read_bytes()
bak=bdir/'native_renderer.c.original'
if not bak.exists():bak.write_bytes(raw)
assert bak.read_bytes()==raw,'Concurrent native_renderer change detected'
s=raw.decode('utf8').replace('\r\n','\n')
def sub(old,new):
    global s
    assert s.count(old)==1,(old,s.count(old))
    s=s.replace(old,new,1)
sub('''global_variable int s_previousScissorState = 0;''',
'''global_variable int s_previousScissorState = 0;
/* Avoid redundant driver state updates within dense PS1 ordering-table
 * split submission. All renderer-owned glScissor writes go through this
 * cache; context recreation invalidates it via ResetDevice. */
global_variable GLint s_cachedScissorBox[4];
global_variable int s_cachedScissorValid;
global_variable u64 s_scissorIssued;
global_variable u64 s_scissorSkipped;''')
sub('''void NativeRenderer_ResetDevice(void)
{
\tNativeRenderer_UpdatePresentationViewport();''',
'''void NativeRenderer_ResetDevice(void)
{
\ts_cachedScissorValid = 0;
\tNativeRenderer_UpdatePresentationViewport();''')
sub('''void NativeRenderer_Shutdown(void)
{
\t/* Resident track geometry''',
'''void NativeRenderer_Shutdown(void)
{
\tPlatform_Log("[CTR Renderer] scissor cache: issued=%llu skipped=%llu\\n",
\t\t(unsigned long long)s_scissorIssued, (unsigned long long)s_scissorSkipped);
\ts_cachedScissorValid = 0;
\t/* Resident track geometry''')
count=s.count('glScissor(')
assert count==6,count
s=s.replace('glScissor(', 'NativeRenderer_ScissorCached(')
anchor='''internal void NativeRenderer_ClearHostRect(int x, int y, int width, int height)
{'''
wrap='''/* A/B switch: debug/gpu_scissor_cache.disable before launching.
 * Calls are skipped ONLY for the exact same integer scissor rectangle.
 * The rasterizer receives the identical effective GL state. */
internal void NativeRenderer_ScissorCached(GLint x, GLint y, GLsizei w, GLsizei h)
{
\tstatic int checked;
\tstatic int enabled = 1;
\tif (!checked)
\t{
\t\tFILE *marker = fopen("debug/gpu_scissor_cache.disable", "rb");
\t\tif (marker) { enabled = 0; fclose(marker); }
\t\tchecked = 1;
\t}
\tif (enabled && s_cachedScissorValid &&
\t    s_cachedScissorBox[0] == x && s_cachedScissorBox[1] == y &&
\t    s_cachedScissorBox[2] == w && s_cachedScissorBox[3] == h)
\t{
\t\ts_scissorSkipped++;
\t\treturn;
\t}
\tglScissor(x, y, w, h);
\ts_scissorIssued++;
\ts_cachedScissorBox[0] = x;
\ts_cachedScissorBox[1] = y;
\ts_cachedScissorBox[2] = w;
\ts_cachedScissorBox[3] = h;
\ts_cachedScissorValid = 1;
}

'''
sub(anchor,wrap+anchor)
p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('SCISSOR_PATCHED',p)
print('BACKUP',bak,'SHA256',hashlib.sha256(raw).hexdigest())
print('NEW_SHA256',hashlib.sha256(p.read_bytes()).hexdigest())
print('REPLACED_GL_SCISSOR_CALLS',count)
