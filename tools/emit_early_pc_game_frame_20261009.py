from PIL import Image
from io import BytesIO
from pathlib import Path
import base64
p=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\level_pc_snapshot_after.ppm')
im=Image.open(p).convert('RGB')
im.thumbnail((1050,650))
buf=BytesIO()
im.save(buf,'JPEG',quality=73,optimize=True)
print('GAME_ONLY='+base64.b64encode(buf.getvalue()).decode(),flush=True)
