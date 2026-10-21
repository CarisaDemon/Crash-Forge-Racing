from pathlib import Path
from PIL import Image,ImageChops,ImageEnhance
root=Path(r'C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\debug')
a=Image.open(root/'level_pc_snapshot_before.ppm').convert('RGB')
b=Image.open(root/'level_pc_snapshot_after.ppm').convert('RGB')
assert a.size==b.size
delta=ImageChops.difference(a,b)
changed=delta.convert('L').point(lambda v:255 if v>=5 else 0)
bounds=changed.getbbox()
total=a.width*a.height
hist=changed.histogram()
pixels=hist[255]
print('SNAPSHOT_DIMENSIONS',a.size,'CHANGED_PIXELS',pixels,'CHANGED_PERCENT',round(100*pixels/total,3),'BOUNDING_BOX',bounds,flush=True)
w=384;h=round(a.height*w/a.width)
images=[a.resize((w,h)),b.resize((w,h)),ImageEnhance.Contrast(delta).enhance(4).resize((w,h))]
out=Image.new('RGB',(w*3,h))
for i,img in enumerate(images):out.paste(img,(i*w,0))
path=root/'level_pc_sameframe_comparison.jpg'
out.save(path,quality=72,optimize=True)
print('COMPARISON_JPEG',path,'BYTES',path.stat().st_size,flush=True)
