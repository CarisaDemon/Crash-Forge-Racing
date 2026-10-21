from pathlib import Path
from PIL import Image
from io import BytesIO
import base64,sys
d=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug')
for md in sys.argv[1:]:
 p=d/f'pc_cull_series_mode_{md}.jpg'
 if not p.exists():continue
 im=Image.open(p).convert('RGB');im.thumbnail((1300,650))
 b=BytesIO();im.save(b,'JPEG',quality=72,optimize=True)
 print('CULLMODE'+md+'='+base64.b64encode(b.getvalue()).decode(),flush=True)
