"""Restore only our four replay QA edits; preserve concurrent edits and other builds."""
from pathlib import Path
import hashlib,shutil
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
files=[
 ('game/MAIN/MainMain.c','backups/replay_loading_clock_20261010/MainMain.c.before',
  'c56466ae5e2531b88bf2664bc2e6525d2b94235a04fb1556f528f1e3c4717f71',
  'e3d99852be021a23216e040749454148e9ac654b83829e342435a0a255a2c0d2'),
 ('platform/native_platform.c','backups/replay_ambient_clock_20261010/platform_native_platform.c',
  '929c9a147089faa1eadd1c6e6f50456ed7a722668f1ebca39bc4bcef526e779d',
  '8d40e341c5f6886c8aebdec719bc33278f1e04304bbae00d761a116b81b744d5'),
 ('platform/native_replay_scheduler.c','backups/replay_ambient_clock_20261010/platform_native_replay_scheduler.c',
  '1e2ad9e26e0fa186badd15254ba14c34a07cfb6fbf94c90f22bd4e8ef72c109b',
  'c17c5ece0939ed284fcad3e43603e1ddb2c0116d9f608c14d487c48cb100b86d'),
 ('include/platform/native_replay_scheduler.h','backups/replay_ambient_clock_20261010/include_platform_native_replay_scheduler.h',
  '3feb473c0e5a279687827dc116b77451d5d25a39d4088b088d8737f1a41e0319',
  '809c10b5430cb10f834f5648a92b921f6d2ce9ee35b5abd66f4047e39bd94507')
]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for dst,bak,changed,original in files:
 a=root/dst;b=root/bak
 assert a.exists() and b.exists(),dst+' missing'
 assert sha(a)==changed, dst+' changed concurrently, abort'
 assert sha(b)==original, bak+' backup changed, abort'
for dst,bak,changed,original in files:
 a=root/dst;b=root/bak
 shutil.copy2(b,a)
 assert sha(a)==original
 print('REPLAY_QA_RESTORED',dst,original,flush=True)
print('REPLAY_QA_SOURCES_RESTORED',len(files),flush=True)
