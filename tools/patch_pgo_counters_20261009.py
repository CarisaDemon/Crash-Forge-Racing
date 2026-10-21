from pathlib import Path
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
pairs={
root/'CMakeLists.txt':('''target_compile_definitions(ctr_native PRIVATE CTR_PGO_TRAINING=1)''','''target_compile_definitions(ctr_native PRIVATE CTR_PGO_TRAINING=1 CTR_PGO_GENERATE=1)'''),
root/'game'/'MAIN'/'MainMain.c':('''\t\t\t\t\t\t\t\tPlatform_Log("[PERF TEST] completed, requesting clean exit\\n");
\t\t\t\t\t\t\t\tPlatform_RequestExit();''','''\t\t\t\t\t\t\t\tPlatform_Log("[PERF TEST] completed, requesting clean exit\\n");
#if defined(CTR_PGO_GENERATE)
\t\t\t\t\t\t\t\t/* The Windows shutdown path may abort after runtime log close.
\t\t\t\t\t\t\t\t * Force counters to disk while the process is healthy. */
\t\t\t\t\t\t\t\t{
\t\t\t\t\t\t\t\t\textern void __gcov_dump(void);
\t\t\t\t\t\t\t\t\tPlatform_Log("[PERF TEST] saving GCC PGO counters\\n");
\t\t\t\t\t\t\t\t\t__gcov_dump();
\t\t\t\t\t\t\t\t}
#endif
\t\t\t\t\t\t\t\tPlatform_RequestExit();''')
}
back=root/'backups'/'pgo_real_profile_20261009';back.mkdir(exist_ok=True,parents=True)
for p,(needle,repl) in pairs.items():
    raw=p.read_bytes(); bak=back/(p.name+'.original')
    if not bak.exists():bak.write_bytes(raw)
    assert bak.read_bytes()==raw
    s=raw.decode('utf8').replace('\r\n','\n')
    assert s.count(needle)==1,(p,s.count(needle))
    s=s.replace(needle,repl,1)
    p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
    print('PATCHED',p)
