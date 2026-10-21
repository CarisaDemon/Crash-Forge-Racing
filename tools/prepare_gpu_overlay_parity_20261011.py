from pathlib import Path
src=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tools\run_turbo_gpu_sweep_20261010.ps1")
dst=src.with_name("run_turbo_gpu_overlay_parity_20261011.ps1")
text=src.read_text(encoding="utf-8-sig")
assert not dst.exists()
assert text.count("'gpu'") == 1, text.count("'gpu'")
mask="(Join-Path $debug 'level_pc_gpu_replace_stress.txt') -Value '2' -NoNewline"
assert text.count(mask)==1
text=text.replace("'gpu'","'overlay_parity'")
text=text.replace(mask,"(Join-Path $debug 'level_pc_gpu_replace_stress.txt') -Value '0' -NoNewline")
target="Write-Output ('MODE='+$Mode)"
assert target in text
text=text.replace(target, """if($Mode -eq 'overlay_parity'){
  New-Item -ItemType File -Path (Join-Path $debug 'level_pc_gpu_ot_marker_stress.enable') -Force | Out-Null
}
"""+target)
dst.write_text("# Same-frame PS1 terrain vs native GPU overlay visual QA. PS1 polygon path is NEVER suppressed.\n"+text,encoding="utf-8")
print("OVERLAY_PARITY_RUNNER",dst)
