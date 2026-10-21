from pathlib import Path
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools")
src=root/"run_turbo_gpu_sweep_20261010.ps1"
dest=root/"run_turbo_gpu_roles_both_20261011.ps1"
a=src.read_text(encoding="utf-8-sig")
assert not dest.exists()
assert a.count("'strict'")>=3
assert "Value '2' -NoNewline" in a
b=a.replace("'strict'","'strict_both'")
b=b.replace("Value '2' -NoNewline","Value '3' -NoNewline")
assert b.count("'strict_both'")>=3
assert "Value '3' -NoNewline" in b
b="# GPU terrain experiment, both native dynamic and ground4x1 roles. Keep user game untouched.\n"+b
dest.write_text(b,encoding="utf-8")
print("GPU_BOTH_ROLES_QA_RUNNER_CREATED",dest)
