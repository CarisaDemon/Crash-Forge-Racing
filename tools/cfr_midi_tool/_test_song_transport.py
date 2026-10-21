import glob, os, time
from pathlib import Path
from song_preview import play_rendered_preview, pause_song_preview, stop_song_preview, song_preview_state
paths=glob.glob(os.path.join(os.environ["TEMP"],"cfr_song_preview_*.wav"))
p=Path(max(paths,key=os.path.getmtime))
print("file",p)
play_rendered_preview(p,start_ms=0)
time.sleep(0.35)
print("playing",song_preview_state())
pause_song_preview()
print("paused",song_preview_state())
play_rendered_preview(p)
time.sleep(0.25)
print("resumed",song_preview_state())
stop_song_preview()
print("stopped",song_preview_state())
