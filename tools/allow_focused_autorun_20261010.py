"""User-authorized focusable unattended gameplay benchmark.
Only skips NOT_FOCUSABLE for explicit QA debug/perf.focused marker.
Normal and unattended unfocused benchmark behavior are unchanged.
"""
from pathlib import Path
import hashlib
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
p=root/"platform"/"native_renderer.c"
raw=p.read_bytes()
nl="\r\n" if b"\r\n" in raw else "\n"
s=raw.decode("utf-8").replace("\r\n","\n")
old=r'''		FILE *bench = fopen("debug/perf.autorun", "rb");
		if (bench != NULL)
		{
			fclose(bench);
			windowFlags |= SDL_WINDOW_NOT_FOCUSABLE;
			Platform_Log("[PERF TEST] SDL window NOT_FOCUSABLE (no desktop input capture)\n");
		}
'''
new=r'''		FILE *bench = fopen("debug/perf.autorun", "rb");
		if (bench != NULL)
		{
			FILE *focused = fopen("debug/perf.focused", "rb");
			const int allowFocus = focused != NULL;
			fclose(bench);
			if (focused != NULL) fclose(focused);
			if (allowFocus)
			{
				/* Only for a user-authorized on-screen A/B. Never interfere
				 * with unattended background perf.autorun by default. */
				Platform_LogWarn("[PERF TEST] user-authorized FOCUSABLE gameplay benchmark\n");
			}
			else
			{
				windowFlags |= SDL_WINDOW_NOT_FOCUSABLE;
				Platform_Log("[PERF TEST] SDL window NOT_FOCUSABLE (no desktop input capture)\n");
			}
		}
'''
if s.count(old)!=1: raise RuntimeError("Expected one benchmark window block, got "+str(s.count(old)))
if p.read_bytes()!=raw:raise RuntimeError("Concurrent source edit; aborting")
backup=root/"backups"/"focused_autorun_20261010"
backup.mkdir(parents=True,exist_ok=True)
dest=backup/(p.name+".before_"+hashlib.sha256(raw).hexdigest()[:12]+".bak")
if not dest.exists():dest.write_bytes(raw)
p.write_bytes(s.replace(old,new,1).replace("\n",nl).encode("utf-8"))
print("BACKUP",dest)
print("PATCHED default behavior unchanged. Only debug/perf.focused skips NOT_FOCUSABLE.")
