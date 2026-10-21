from pathlib import Path
from PIL import Image
from io import BytesIO
import base64
d=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug')
for scale in ('2.0','2.5'):
 p=d/f'level_pc_depth_scale_{scale}.jpg'
 if not p.exists():continue
 im=Image.open(p);im.thumbnail((880,550))
 b=BytesIO();im.save(b,'JPEG',quality=72,optimize=True)
 print('IMAGE'+scale.replace('.','_')+'='+base64.b64encode(b.getvalue()).decode())
