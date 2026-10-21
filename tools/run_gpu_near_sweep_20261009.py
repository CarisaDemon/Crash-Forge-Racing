"""Serial native GPU fallback QA, never simultaneous benchmarks."""
from pathlib import Path
import subprocess,sys,time
script=Path(__file__).with_name('run_pc_gpu_near_fallback_ab_20261009.py')
for gate in (450,850):
 print('START_GATE',gate,time.strftime('%H:%M:%S'),flush=True)
 proc=subprocess.run([sys.executable,str(script),str(gate)],check=False)
 print('GATE_DONE',gate,'EXIT',proc.returncode,time.strftime('%H:%M:%S'),flush=True)
 if proc.returncode!=0:
  raise SystemExit(proc.returncode)
print('ALL_GATES_DONE',flush=True)
