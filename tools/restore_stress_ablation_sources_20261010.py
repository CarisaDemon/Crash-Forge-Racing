"""Restore only temporary stress-stage QA patches; leave all other game edits alone."""
from pathlib import Path
import hashlib
b=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
items=[
 ('game/MAIN/MainFrame_RenderFrame.c','backups/stress_render_ablation_20261010/MainFrame_RenderFrame.c.before',
  'cf29005cae8c4905b0ba9daa851c7053b2dac24521ba22a3f24a97835ca7d135',
  '2c86d7b1e31e45b123b7c13581a25bc918b4c8bfb0bc4308e4616ada55a4b0cf'),
 ('platform/native_perf.c','backups/stress_resource_timing_20261010/native_perf.c.before',
  '860d17a8e8071329caf11472ea4188f661b61eda4e7b4f60d11213746e62263f',
  'f7cfa70cb2d17b422958a3ca379e353270514daad36528ac83398730156551dc')
]
for path,bak,expected,currentOrig in items:
 p=b/path;src=p.read_bytes();orig=(b/bak).read_bytes()
 assert hashlib.sha256(src).hexdigest()==expected,'Concurrent change in '+path
 assert hashlib.sha256(orig).hexdigest()==currentOrig,'Corrupted backup '+bak
for path,bak,expected,currentOrig in items:
 p=b/path;p.write_bytes((b/bak).read_bytes())
 assert hashlib.sha256(p.read_bytes()).hexdigest()==currentOrig
 print('RESTORED_BYTE_EXACT',path,currentOrig,flush=True)
g=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music')
h=hashlib.sha256((g/'ctr-native.exe').read_bytes()).hexdigest()
print('MAIN_EXECUTABLE_SHA',h,flush=True)
assert h=='070b166321a1e926249f77829dd70bced7b8aa67249051c7f9b2a9e128d67e32'
