"""Experiment: non-blocking GL vertex stream orphan before upload. QA-only marker."""
from pathlib import Path
import hashlib,shutil
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
file=root/'platform/native_renderer.c'
old=file.read_bytes()
sha=hashlib.sha256(old).hexdigest()
assert sha=='e8e2acbdf5d6de717be30c1e2cdbd12f45f9d1aa1ba0150d64e1baef900bd167', 'Source changed since inspection: '+sha
assert b'gpu_vbo_orphan_qa.enable' not in old
eol=b'\r\n' if b'\r\n' in old else b'\n'
def enc(s):return s.encode('ascii').replace(b'\n',eol)
needle=enc('''	glBufferSubData(GL_ARRAY_BUFFER, 0, num_vertices * sizeof(GrVertex), vertices);
	NativePerf_EndScope(NATIVE_PERF_BUCKET_RENDERER_VERTEX_UPLOAD);''')
repl=enc('''#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
	/* Optional stress-only buffer rename: if the GPU is still consuming the
	 * previous contents, GL can allocate fresh storage instead of stalling
	 * glBufferSubData. VAO attribute layout remains bound to the same VBO id.
	 * Never applied outside timed QA stress runs. */
	static int orphanMarkerRead, orphanMarkerEnabled, orphanLogged;
	if (!orphanMarkerRead)
	{
		FILE *f=fopen("debug/gpu_vbo_orphan_qa.enable","rb");
		orphanMarkerEnabled=(f!=NULL);
		if(f)fclose(f);
		orphanMarkerRead=1;
	}
	if (orphanMarkerEnabled && NativePerf_IsStressTestMeasuring() &&
	    num_vertices > 0)
	{
		glBufferData(GL_ARRAY_BUFFER, (GLsizeiptr)num_vertices *
		             sizeof(GrVertex), NULL, GL_STREAM_DRAW);
		if(!orphanLogged)
		{
			orphanLogged=1;
			Platform_Log("[GPU VBO QA] GL buffer orphaning active during stress\\\\n");
		}
	}
#endif
	glBufferSubData(GL_ARRAY_BUFFER, 0, num_vertices * sizeof(GrVertex), vertices);
	NativePerf_EndScope(NATIVE_PERF_BUCKET_RENDERER_VERTEX_UPLOAD);''')
assert old.count(needle)==1,'vertex upload anchor changed'
new=old.replace(needle,repl,1)
backupdir=root/'backups'/'gpu_vbo_orphan_20261010'
backupdir.mkdir(parents=True,exist_ok=True)
backup=backupdir/'native_renderer.c.before'
assert not backup.exists(),'backup already exists'
shutil.copy2(file,backup)
assert backup.read_bytes()==old
file.write_bytes(new)
print('VBO_QA_PATCH_OK',sha,hashlib.sha256(new).hexdigest(),str(backup),flush=True)
