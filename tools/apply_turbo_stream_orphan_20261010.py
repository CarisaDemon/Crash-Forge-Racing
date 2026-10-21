"""QA-only VBO orphaning experiment, from Turbocharged GL_STREAM_DRAW upload.
Only stress runs with explicit marker use it; game installed/default unchanged.
"""
from pathlib import Path
import hashlib
r=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
path=r/"platform"/"native_renderer.c"
raw=path.read_bytes()
newline="\r\n" if b"\r\n" in raw else "\n"
s=raw.decode("utf-8").replace("\r\n","\n")
old=s
anchor='''\t// assert(num_vertices <= MAX_VERTEX_BUFFER_SIZE);
\tNativeRenderer_BindVertexBuffer();

\tglBufferSubData(GL_ARRAY_BUFFER, 0, num_vertices * sizeof(GrVertex), vertices);
\tNativePerf_EndScope(NATIVE_PERF_BUCKET_RENDERER_VERTEX_UPLOAD);
'''
repl='''\t// assert(num_vertices <= MAX_VERTEX_BUFFER_SIZE);
\tNativeRenderer_BindVertexBuffer();

#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
\t/* Turbocharged-style GL_STREAM_DRAW storage orphaning, Opt-in STRESS
\t * measurement ONLY. Keeping the existing double-buffered VAOs intact
\t * preserves all vertex attributes and every draw-call start index.
\t * Exact batch-sized storage avoids allocating the maximum one-million
\t * vertices for each small OT split/upload. Normal play remains classic. */
\t{
\t\tstatic int checked, requested, logged;
\t\tif (!checked)
\t\t{
\t\t\tFILE *flag=fopen("debug/gpu_stream_orphan_stress.enable","rb");
\t\t\trequested=flag!=NULL;
\t\t\tif (flag)fclose(flag);
\t\t\tchecked=1;
\t\t}
\t\tif (requested && NativePerf_IsStressTestMeasuring() && num_vertices > 0)
\t\t{
\t\t\tconst GLsizeiptr bytes=(GLsizeiptr)num_vertices*(GLsizeiptr)sizeof(GrVertex);
\t\t\tglBufferData(GL_ARRAY_BUFFER,bytes,NULL,GL_STREAM_DRAW);
\t\t\tif(!logged)
\t\t\t{
\t\t\t\tPlatform_Log("[CTR GPU STREAM] STRESS: GL_STREAM_DRAW orphaning enabled; first batch=%u bytes\\\\n",(unsigned)bytes);
\t\t\t\tlogged=1;
\t\t\t}
\t\t}
\t}
#endif
\tglBufferSubData(GL_ARRAY_BUFFER, 0, num_vertices * sizeof(GrVertex), vertices);
\tNativePerf_EndScope(NATIVE_PERF_BUCKET_RENDERER_VERTEX_UPLOAD);
'''
assert s.count(anchor)==1, "Expected unique VBO upload anchor, got "+str(s.count(anchor))
s=s.replace(anchor,repl,1)
assert path.read_bytes()==raw,"Concurrent edit"
backups=r/"backups"/"turbo_stream_orphan_20261010"
backups.mkdir(parents=True,exist_ok=True)
dest=backups/(path.name+".before_"+hashlib.sha256(raw).hexdigest()[:12]+".bak")
if not dest.exists():dest.write_bytes(raw)
path.write_bytes(s.replace("\n",newline).encode("utf-8"))
print("BACKUP",dest)
print("PATCHED",path,"characters+",len(s)-len(old))
print("ONLY debug/gpu_stream_orphan_stress.enable + active stress enables orphaning")
