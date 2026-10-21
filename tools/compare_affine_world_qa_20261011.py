from pathlib import Path
from PIL import Image, ImageChops, ImageStat, ImageDraw
root=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010\debug\qa_sweeps")
sources=[
 ("Smooth B5, before",root/"strict_b5_before.ppm"),
 ("Affine B5, before",root/"strict_affine_b5_before.ppm"),
 ("Smooth B5, after",root/"strict_b5_after.ppm"),
 ("Affine B5, after",root/"strict_affine_b5_after.ppm")
]
imgs=[Image.open(f).convert("RGB") for _,f in sources]
for (lbl,file),im in zip(sources,imgs):
 print("CAPTURE",lbl, im.size,file.stat().st_size)
assert len({i.size for i in imgs})==1
def metrics(a,b,label):
 dif=ImageChops.difference(a,b)
 histogram=dif.convert("L").point(lambda v:255 if v>=5 else 0).histogram()
 pixels=histogram[255]
 print("COMPARE",label,"DIFF_GT5_PIXELS",pixels,"PCT",round(100*pixels/(a.width*a.height),3),"MEAN_RGB",list(map(lambda n:round(n,2),ImageStat.Stat(dif).mean)),"BBOX",dif.getbbox())
 return pixels/(a.width*a.height)
before=metrics(imgs[0],imgs[1],"pre_B5_control_camera")
after=metrics(imgs[2],imgs[3],"post_B5_shader_and_scene")
metrics(imgs[0],imgs[2],"smooth_native_effect")
metrics(imgs[1],imgs[3],"affine_native_effect")
print("CAMERA_CONTROL_MATCH",before < 0.015,"NOTE: false means screenshots cannot establish shader-only pixel parity")
w=570
h=round(imgs[0].height*w/imgs[0].width)
canvas=Image.new("RGB",(2*w,2*(h+26)))
d=ImageDraw.Draw(canvas)
for idx,((label,_),im) in enumerate(zip(sources,imgs)):
 x=(idx%2)*w
 y=(idx//2)*(h+26)
 d.text((x+10,y+6),label,fill=(240,240,240))
 canvas.paste(im.resize((w,h)),(x,y+26))
out=root/"strict_affine_vs_smooth_side_by_side.jpg"
canvas.save(out,quality=82,optimize=True)
print("COMPARE_IMAGE",out)
