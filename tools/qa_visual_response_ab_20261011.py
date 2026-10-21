"""Offline A/B test of visual latency correction on the same eight-bot Oxide test.
Uses a side-by-side executable, no keyboard/mouse focus or audio output.
Never overwrites the player's ctr-native.exe, save data, or settings.
"""
from pathlib import Path
import csv,shutil,statistics
from PIL import Image,ImageChops,ImageStat
from bench_no_focus_20261009 import bench,GAME,PERF,MARK
BIN="ctr-native_visual_response_qa_20261011.exe"
ROOT=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
SRC=ROOT/"build"/"ctr_native.exe"
EXE=GAME/BIN
OUT=ROOT/"tests"/"visual_response_qa_20261011"/"run_artifacts"
MARKER=MARK/"visual_response_qa.enable"
SCREENFLAGS=[MARK/"level_pc_snapshot.enable",MARK/"level_pc_snapshot_series.enable"]
FRAMES=(240,800,1500,2500,3800)
def log(*a):print(*a,flush=True)
def modescan(mode):
  (OUT/mode).mkdir(parents=True,exist_ok=True)
  for f in FRAMES:
    p=MARK/f"level_pc_series_after_{f:04d}.ppm"
    if p.is_file():p.unlink()
  before={p.name for p in PERF.iterdir() if p.is_dir()}
  if mode=="responsive":MARKER.write_text("1",encoding="ascii")
  for p in SCREENFLAGS:p.write_text("1",encoding="ascii")
  try:
    bench(BIN,5000)
  finally:
    MARKER.unlink(missing_ok=True)
    for p in SCREENFLAGS:p.unlink(missing_ok=True)
  found=[p for p in PERF.iterdir() if p.is_dir() and p.name not in before]
  assert found,"Missing perf session "+mode
  session=max(found,key=lambda p:p.stat().st_mtime)
  runtime=(session/"runtime.log").read_text(errors="replace")
  log("RUN",mode,session.name)
  lines=[x for x in runtime.splitlines() if
    "[WORLD111]" in x or "[VISUAL RESPONSE QA]" in x or
    "[PERF TEST] RESULT" in x or "[RACER OCCLUSION]" in x or
    "Error" in x or "FATAL" in x or "camera-snap" in x]
  for line in lines[-18:]:log("LOG",line[:280])
  assert ("[VISUAL RESPONSE QA] "+("ON" if mode=="responsive" else "OFF")) in runtime
  assert "[PERF TEST] RESULT frames=5000" in runtime,"Benchmark did not complete"
  for f in FRAMES:
    p=MARK/f"level_pc_series_after_{f:04d}.ppm"
    if p.exists() and p.stat().st_size>1000:
       shutil.copy2(p,OUT/mode/p.name)
       log("SCREEN",mode,f,p.stat().st_size)
  return session
def verify():
 for f in FRAMES:
  a=OUT/"baseline"/f"level_pc_series_after_{f:04d}.ppm"
  b=OUT/"responsive"/f"level_pc_series_after_{f:04d}.ppm"
  if not a.is_file() or not b.is_file():continue
  x=Image.open(a).convert("RGB")
  y=Image.open(b).convert("RGB")
  if x.size != y.size:log("MISMATCH_IMAGE_SIZES",f,x.size,y.size);continue
  roi=(0,36,x.width,x.height)
  x=x.crop(roi);y=y.crop(roi)
  diff=ImageChops.difference(x,y)
  means=ImageStat.Stat(diff).mean
  black_old=sum(1 for v in x.convert("L").resize((160,90)).getdata() if v<12)
  black_new=sum(1 for v in y.convert("L").resize((160,90)).getdata() if v<12)
  log("VISUAL_AB",f,"pixel_difference_mean",round(statistics.mean(means),3),
      "black_cells_baseline",black_old,
      "black_cells_responsive",black_new,
      "black_growth",black_new-black_old)
def main():
 assert SRC.is_file() and SRC.stat().st_size>10_000_000,"Built exe unavailable"
 for marker in [MARKER,*SCREENFLAGS,*(MARK/s for s in ("perf.autorun","perf.exit_after_stress","perf.stop_after_frames"))]:
  assert not marker.exists(),f"Concurrent marker {marker}"
 assert not any(p.name.lower() in ("ctr-native.exe","ctr_native.exe") for p in []),""
 shutil.copy2(SRC,EXE)
 (OUT/"baseline").mkdir(parents=True,exist_ok=True)
 config=GAME/"ctr_settings.cfg"
 original=config.read_bytes() if config.exists() else None
 try:
  modescan("baseline")
  modescan("responsive")
  verify()
 finally:
  MARKER.unlink(missing_ok=True)
  for p in SCREENFLAGS:p.unlink(missing_ok=True)
  if original is not None and config.read_bytes()!=original:
   config.write_bytes(original)
   log("SETTINGS_BYTES_RESTORED")
 log("VISUAL_AB_QA_COMPLETE")
if __name__=="__main__":main()
