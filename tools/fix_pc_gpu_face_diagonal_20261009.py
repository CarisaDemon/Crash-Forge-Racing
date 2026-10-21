from pathlib import Path
import hashlib
r=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
p=r/'game'/'226'/'226_00_DrawLevelOvr1P.c'
bak=r/'backups'/'pc_gpu_triangle_winding_20261009'
bak.mkdir(parents=True,exist_ok=True)
data=p.read_bytes()
safe=bak/'226_00_DrawLevelOvr1P.c.before'
if not safe.exists():safe.write_bytes(data)
assert safe.read_bytes()==data,'Another task has changed source'
s=data.decode('utf8').replace('\r\n','\n')
old='static const u8 faceToTriangle[6] = {0, 1, 3, 1, 2, 3};'
new='/* Retail GT3 topology: first 0-1-2, second 1-3-2. */\n        static const u8 faceToTriangle[6] = {0, 1, 2, 1, 3, 2};'
assert s.count(old)==1,'Triangle topology marker unexpectedly changed'
s=s.replace(old,new,1)
p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('GPU_FACE_TRIANGLE_TOPOLOGY_FIXED',p)
print('BEFORE_HASH',hashlib.sha256(data).hexdigest())
print('AFTER_HASH',hashlib.sha256(p.read_bytes()).hexdigest())
print('No game EXE modified; next experimental build will include the correction')
