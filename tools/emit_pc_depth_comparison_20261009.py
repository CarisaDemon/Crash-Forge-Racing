from pathlib import Path
from PIL import Image
from io import BytesIO
import base64
root=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug')
for mode in ('no_depth','depth'):
    im=Image.open(root/f'level_pc_depth_topology_{mode}.jpg')
    im.thumbnail((1050,345))
    buf=BytesIO()
    im.save(buf,'JPEG',quality=66,optimize=True)
    print('IMAGE_'+mode.upper()+'='+base64.b64encode(buf.getvalue()).decode(),flush=True)
