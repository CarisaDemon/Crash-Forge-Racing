from pathlib import Path
src=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools\run_turbo_gpu_multilod_20261011.ps1")
dst=src.with_name("run_turbo_gpu_multilod_near672_20261011.ps1")
assert src.exists() and not dst.exists()
text=src.read_text(encoding="utf-8-sig")
assert text.count("'strict_multilod'")>=4
text=text.replace("'strict_multilod'","'strict_multilod_near672'")
needle="Write-Output ('MODE='+$Mode)"
assert text.count(needle)==1
text=text.replace(needle,"""# No GPU mesh may intersect the PS1 near-clipping/subdivision zone.
# Every vertex of every queued quad must stay at >=672 camera depth.
Set-Content -LiteralPath (Join-Path $debug 'level_pc_gpu_near_fallback_stress.txt') -Value '672' -NoNewline
"""+needle)
dst.write_text(text,encoding="utf-8")
print("MULTILOD_NEAR672_QA",dst)
