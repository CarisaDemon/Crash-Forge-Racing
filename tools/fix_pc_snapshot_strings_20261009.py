from pathlib import Path
p=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source\platform\native_renderer.c')
raw=p.read_bytes()
s=raw.decode('utf8').replace('\r\n','\n')
a=s.index('static void NativeRenderer_CaptureGameViewportPPM(')
b=s.index('static int NativeRenderer_LevelPCShouldCaptureSnapshot(',a)
block=s[a:b]
assert block.count(r'\\n')==5,repr(block[block.index('fprintf'):block.index('fprintf')+70])
block=block.replace(r'\\n',r'\n')
s=s[:a]+block+s[b:]
p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('FIXED_PPM_HEADER_ESCAPES')
