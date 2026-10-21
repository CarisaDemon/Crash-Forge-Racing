from pathlib import Path
from PIL import Image,ImageChops
from io import BytesIO
import base64
dir=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug')
a=Image.open(dir/'level_pc_snapshot_after_retail_ot.ppm').convert('RGB')
b=Image.open(dir/'level_pc_snapshot_after_gte_depth_interop.ppm').convert('RGB')
w=540
c=Image.new('RGB',(w*2,round(a.height*w/a.width)))
for i,im in enumerate((a,b)):
 im=im.resize((w,c.height))
 c.paste(im,(i*w,0))
out=BytesIO();c.save(out,'JPEG',quality=70,optimize=True)
print('PAIR_BASE64='+base64.b64encode(out.getvalue()).decode())
print('IMAGE_SIZES',a.size,b.size)
