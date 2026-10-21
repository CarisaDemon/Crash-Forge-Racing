"""Opt-in QA marker giving external Win32 resource sampler exact stress phase."""
from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
p=root/'platform/native_perf.c'
b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='f7cfa70cb2d17b422958a3ca379e353270514daad36528ac83398730156551dc'
backup=root/'backups'/'stress_resource_timing_20261010'
backup.mkdir(parents=True,exist_ok=True)
bak=backup/'native_perf.c.before'
if bak.exists():assert bak.read_bytes()==b
else:bak.write_bytes(b)
eol=b'\r\n' if b'\r\n' in b else b'\n'
def change(old,new):
 global b
 old=old.encode('utf8').replace(b'\n',eol)
 new=new.encode('utf8').replace(b'\n',eol)
 assert b.count(old)==1,(old[:85],b.count(old))
 b=b.replace(old,new)
change('void NativePerf_SetStressTestActive(int active)\n{',
'''/* External resource profiler phase signal; only created when opted in.
 * Creates/updates a private diagnostic marker. No gameplay effect. */
static void NativePerf_QAResourcePhase(const char *phase,int append)
{
    FILE *f=fopen("debug/stress_resource_timing_qa.enable","rb");
    if(!f)return;
    fclose(f);
    f=fopen("debug/stress_resource_timing_qa.active",append?"ab":"wb");
    if(!f)return;
    fprintf(f,"%s\\n",phase);
    fclose(f);
}
void NativePerf_SetStressTestActive(int active)
{''')
change('''\ts_stressTestActive = 0;
\ts_stressTestMeasuring = 0;
\tPlatform_LogFlush();
}''',
'''\tNativePerf_QAResourcePhase("end",1);
\ts_stressTestActive = 0;
\ts_stressTestMeasuring = 0;
\tPlatform_LogFlush();
}''')
change('''\ts_stressTestMeasuring = 1;
\ts_stressStartFrameIndex = s_frameIndex;''',
'''\ts_stressTestMeasuring = 1;
\tNativePerf_QAResourcePhase("begin",0);
\ts_stressStartFrameIndex = s_frameIndex;''')
p.write_bytes(b)
print('PERF_QA_PHASE_PATCHED',hashlib.sha256(b).hexdigest())
