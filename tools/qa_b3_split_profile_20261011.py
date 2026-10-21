"""Read-only B3 custom model split-state profile, isolated x86 QA.
No user input or game exe changes. 5000 Oxide bot-stress frames.
"""
from pathlib import Path
import os,shutil,re,hashlib
from bench_no_focus_20261009 import bench,GAME,PERF,MARK
R=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
src=R/"build_fast"/"ctr_native.exe"
qa=GAME/"ctr-native_b3split_profile_qa_20261011.exe"
marks=("perf.autorun","perf.exit_after_stress","perf.stop_after_frames")
assert src.is_file() and src.stat().st_size>20000000 and not qa.exists()
assert not any((MARK/m).exists() for m in marks)
old=os.environ.get("CTR_QA_B3_SPLITS")
pre={p.name for p in PERF.iterdir() if p.is_dir()}
with src.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
shutil.copy2(src,qa)
print("B3_PROFILE_QA_EXE",qa,qa.stat().st_size,digest,flush=True)
try:
    os.environ["CTR_QA_B3_SPLITS"]="1"
    bench(qa.name,5000)
    dirs=[p for p in PERF.iterdir() if p.is_dir() and p.name not in pre]
    assert dirs,"No profiler output directory"
    session=max(dirs,key=lambda p:p.stat().st_mtime)
    log=(session/"runtime.log").read_text(encoding="utf8",errors="replace")
    events=[l.strip() for l in log.splitlines() if "[B3 SPLIT PROFILE]" in l]
    assert any("enabled" in s for s in events),events
    summary=re.findall(r"\[PERF TEST\] RESULT frames=5000[^\r\n]*",log)
    assert summary,"Stress 5000 did not complete"
    folder=R/"tests"/"b3_split_profile_20261011"
    folder.mkdir(parents=True,exist_ok=True)
    (folder/"events.txt").write_text("SESSION: "+session.name+"\n"+
        "\n".join(events)+"\n"+summary[-1]+"\n",encoding="utf8")
    print("B3_PROFILE_SESSION",session.name,flush=True)
    print("B3_PROFILE_EVENTS",len(events),flush=True)
    print("B3_PROFILE_FIRST",events[:3],flush=True)
    print("B3_PROFILE_LAST",events[-5:],flush=True)
    print("B3_PROFILE_STRESS_RESULT",summary[-1],flush=True)
finally:
    if old is None:os.environ.pop("CTR_QA_B3_SPLITS",None)
    else:os.environ["CTR_QA_B3_SPLITS"]=old
    for m in marks:
        (MARK/m).unlink(missing_ok=True)
    try:qa.unlink();print("B3_PROFILE_QA_EXE_REMOVED",flush=True)
    except PermissionError:print("B3_PROFILE_QA_EXE_LOCKED",flush=True)
