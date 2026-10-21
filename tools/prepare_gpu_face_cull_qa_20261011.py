from pathlib import Path
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools")
src=root/"run_turbo_gpu_overlay_parity_20261011.ps1"
out=root/"run_turbo_gpu_facecull_qa_20261011.ps1"
assert not out.exists()
data=src.read_text(encoding="utf-8-sig")
target="Write-Output ('MODE='+$Mode)"
assert data.count(target)==1
data=data.replace(target,"""# Explicit face winding comparison: retain PS1 OT output and overlay the
# native static VBO with PS1-derived front/back orientation classification.
New-Item -Path (Join-Path $debug 'level_pc_gpu_per_face_cull_stress.enable') -ItemType File -Force | Out-Null
"""+target)
out.write_text(data,encoding="utf-8")
print("FACE_CULL_OVERLAY_QA_SCRIPT",out)
