from pathlib import Path
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools")
src=root/"run_turbo_gpu_sweep_20261010.ps1"
dst=root/"run_turbo_gpu_projection_parity_20261011.ps1"
assert not dst.exists(),dst
text=src.read_text(encoding="utf-8-sig")
a="'buckets')][string]$Mode"
b="'buckets','gpu_geometry_parity')][string]$Mode"
assert text.count(a)==1
text=text.replace(a,b)
a="if($Mode -notin @('baseline','stream','selector','nclip_verify','nclip_fast','projection','buckets')){"
b="if($Mode -notin @('baseline','stream','selector','nclip_verify','nclip_fast','projection','buckets','gpu_geometry_parity')){"
assert text.count(a)==1
text=text.replace(a,b)
a="Write-Output ('MODE='+$Mode)"
b="""if($Mode -eq 'gpu_geometry_parity'){
 New-Item -ItemType File -Path (Join-Path $debug 'level_pc_geometry_parity_qa.enable') -Force | Out-Null
}
Write-Output ('MODE='+$Mode)"""
assert text.count(a)==1
text=text.replace(a,b)
dst.write_text("# Internal silent transform-feedback XY/SZ comparison against PS1 GTE; NO GPU raster overlay.\n"+text,encoding="utf-8")
print('GTE_VS_GPU_PARITY_QA_RUNNER',dst)
