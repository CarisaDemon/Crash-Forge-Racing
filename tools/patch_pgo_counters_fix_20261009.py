from pathlib import Path
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
c=root/'CMakeLists.txt'
p=root/'game'/'MAIN'/'MainMain.c'
bdir=root/'backups'/'pgo_real_profile_20261009'
bdir.mkdir(exist_ok=True,parents=True)
for f in (c,p):
    raw=f.read_bytes()
    target=bdir/(f.name+'.original')
    if not target.exists():target.write_bytes(raw)
    assert target.read_bytes()==raw
s=c.read_bytes().decode('utf8').replace('\r\n','\n')
old='target_compile_definitions(ctr_native PRIVATE CTR_PGO_TRAINING=1)'
assert s.count(old)==2
s=s.replace(old,'target_compile_definitions(ctr_native PRIVATE CTR_PGO_TRAINING=1 CTR_PGO_GENERATE=1)',1)
c.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('PATCHED',c)
s=p.read_bytes().decode('utf8').replace('\r\n','\n')
old='''\t\t\t\t\t\t\t\tPlatform_Log("[PERF TEST] completed, requesting clean exit\\n");
\t\t\t\t\t\t\t\tPlatform_RequestExit();'''
new='''\t\t\t\t\t\t\t\tPlatform_Log("[PERF TEST] completed, requesting clean exit\\n");
#if defined(CTR_PGO_GENERATE)
\t\t\t\t\t\t\t\t{
\t\t\t\t\t\t\t\t\textern void __gcov_dump(void);
\t\t\t\t\t\t\t\t\tPlatform_Log("[PERF TEST] saving GCC PGO counters\\n");
\t\t\t\t\t\t\t\t\t__gcov_dump();
\t\t\t\t\t\t\t\t}
#endif
\t\t\t\t\t\t\t\tPlatform_RequestExit();'''
assert s.count(old)==1,(p,s.count(old))
s=s.replace(old,new,1)
p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('PATCHED',p)
