"""Restore rejected CFR performance prototypes, without touching installed game.
Guard exact SHA256 prefixes from QA run and preserve the experimental variants.
"""
from pathlib import Path
from shutil import copy2
import hashlib
r=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
qa=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010")
g=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music")
expect=[
 ("game/226/226_00_DrawLevelOvr1P.c",
  "backups/gpu_multilod_qa_20261011/226_00_DrawLevelOvr1P.c",
  "5A0D4C33DEF60C744752EBA5","D08797DC54ACBA6CCAD4B565"),
 ("platform/native_level_pc.c",
  "backups/gpu_multilod_qa_20261011/native_level_pc.c",
  "A1AB893663FCF188DDE3F5EE","891C2DB09796CFDE7366BEB2"),
 ("include/platform/native_renderer.h",
  "backups/gpu_multilod_qa_20261011/native_renderer.h",
  "4F0A97702B10E08D8DCF1AF5","581A4A4527320D5A7D04DFF6"),
 ("game/RenderLevel/RenderLists.c",
  "backups/frustum_stress_A_B_20261011/RenderLists.c",
  "7CB6CA0234491737DEF9CF93","1F122343B1C60B92A00ECD96")
]
def digest(f):
 return hashlib.sha256(f.read_bytes()).hexdigest().upper()
prod=g/"ctr-native.exe"
start=digest(prod)
assert start.startswith("6EE7E599EEBC6B006037DC"),"Production changed concurrently; stop."
for rel,backup,curSHA,oldSHA in expect:
 f=r/rel;b=r/backup
 assert f.is_file() and b.is_file()
 assert digest(f).startswith(curSHA),(f,digest(f)[:24])
 assert digest(b).startswith(oldSHA),(b,digest(b)[:24])
import subprocess
# Refuse to replace code while CTR is running; Windows tasklist is read-only.
out=subprocess.run(["tasklist","/FO","CSV","/NH"],capture_output=True,text=True,check=True).stdout
assert not any(("ctr_native.exe" in row.lower() or "ctr-native.exe" in row.lower()) for row in out.splitlines()),"Game is running."
archive=r/"backups/gpu_pipeline_rejected_20261011"
assert not archive.exists(),"Archive exists, do not overwrite."
archive.mkdir(parents=True)
for rel,backup,_,_ in expect:
 current=r/rel
 archived=archive/current.name
 copy2(current,archived)
 assert digest(archived)==digest(current)
 copy2(r/backup,current)
 assert digest(current)==digest(r/backup)
 print("RESTORED",rel,"SHA",digest(current)[:20])
pre=qa/"ctr_native_before_multilod_20261011.exe"
active=qa/"ctr_native.exe"
assert pre.is_file() and active.is_file()
copy2(active,archive/"ctr_native_rejected_frustum_gpu.exe")
copy2(pre,active)
print("QA_EXE_RESTORED_SHA",digest(active)[:24])
assert digest(prod)==start,"Production exe unexpectedly changed."
print("PRODUCTION_EXE_NOT_TOUCHED",digest(prod)[:24])
print("REJECTED_PROTOTYPES_ARCHIVED",archive)
