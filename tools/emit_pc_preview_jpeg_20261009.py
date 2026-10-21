from PIL import Image
from io import BytesIO
import base64
from pathlib import Path
p=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug\level_pc_sameframe_comparison.jpg')
im=Image.open(p).convert('RGB');im.thumbnail((1080,345))
buf=BytesIO();im.save(buf,format='JPEG',quality=60,optimize=True)
print('IMAGE_BASE64='+base64.b64encode(buf.getvalue()).decode())
