from pathlib import Path
p=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools")
source=(p/"run_turbo_gpu_roles_both_20261011.ps1").read_text(encoding="utf-8-sig")
assert source.count("'strict_both'")>=4
needle="Write-Output ('MODE='+$Mode)"
assert source.count(needle)==1
for mode,near in [("strict_both_lod",False),("strict_both_lod_near640",True)]:
 target=p/f"run_turbo_gpu_{mode}_20261011.ps1"
 assert not target.exists()
 text=source.replace("'strict_both'",f"'{mode}'")
 block=f"""# Strict retail texture-LOD match: reject near/detail blocks in GPU cache.
New-Item -Path (Join-Path $debug 'level_pc_gpu_lod_guard.enable') -ItemType File -Force | Out-Null
"""
 if near:
  block+="""# Preserve near-camera PS1 subdivision/clipping at Z < 640.
Set-Content -LiteralPath (Join-Path $debug 'level_pc_gpu_near_fallback_stress.txt') -Value '640' -NoNewline
"""
 text=text.replace(needle,block+needle)
 target.write_text(text,encoding="utf-8")
 print("STRICT_GPU_LOD_TEST",mode,target)
