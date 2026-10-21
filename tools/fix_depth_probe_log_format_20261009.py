from pathlib import Path
p=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source\platform\native_gpu.c')
data=p.read_bytes()
s=data.decode('utf8').replace('\r\n','\n')
old='nativeCandidate=%d texFmt=%d'+'\n'+'",'
new='nativeCandidate=%d texFmt=%d'+r'\n'+'",'
assert s.count(old)==1,s.count(old)
assert new not in s
s=s.replace(old,new,1)
p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('FIXED_UNESCAPED_C_FORMAT_STRING',p)
