from pathlib import Path
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools")
src=root/"run_turbo_gpu_roles_both_20261011.ps1"
dst=root/"run_turbo_gpu_multilod_20261011.ps1"
assert src.exists() and not dst.exists()
data=src.read_text(encoding="utf-8-sig")
assert data.count("'strict_both'")>=4
data=data.replace("'strict_both'","'strict_multilod'")
a="'gpu_stream_orphan_stress.enable','level_pc_gpu_lod_guard.enable',"
b="'gpu_stream_orphan_stress.enable','level_pc_gpu_lod_guard.enable','level_pc_gpu_multilod_stress.enable',"
assert data.count(a)==1
data=data.replace(a,b)
a="Write-Output ('MODE='+$Mode)"
b="""# Multi-LOD GPU terrain cache is opt-in and stress-only; all near/mixed
# material blocks remain on the original PS1 OT pipeline.
New-Item -ItemType File -Path (Join-Path $debug 'level_pc_gpu_multilod_stress.enable') -Force | Out-Null
Write-Output ('MODE='+$Mode)"""
assert data.count(a)==1
data=data.replace(a,b)
dst.write_text(data,encoding="utf-8")
print("MULTILOD_A_B_STRESS_RUNNER",dst)
