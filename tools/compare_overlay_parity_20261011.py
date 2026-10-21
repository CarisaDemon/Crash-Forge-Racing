from pathlib import Path
from PIL import Image,ImageChops,ImageStat,ImageDraw
import re
p=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010\debug\qa_sweeps")
a={}
for mode in ("smooth","affine"):
 for part in ("before","after"):
  path=p/("overlay_"+mode+"_"+part+".ppm")
  a[mode,part]=Image.open(path).convert("RGB")
  print("CAPTURE",mode,part,a[mode,part].size,path.stat().st_size)
def score(x,y,desc):
 d=ImageChops.difference(x,y)
 hist=d.convert("L").point(lambda v:255 if v>=5 else 0).histogram()
 pix=hist[255];ratio=100*pix/(x.width*x.height)
 avg=[round(f,3) for f in ImageStat.Stat(d).mean]
 print("VISUAL_COMPARE",desc,"gt5",pix,"pct",round(ratio,3),"avgRGB",avg,"bbox",d.getbbox())
 return ratio,avg,d
match=score(a["smooth","before"],a["affine","before"],"same_scene_control_PS1")[0]
for mode in ("smooth","affine"):
 before=a[mode,"before"]
 after=a[mode,"after"]
 score(before,after,mode+"_GPU_overlay_vs_original_PS1")
score(a["smooth","after"],a["affine","after"],"GPU_shader_variant_result")
print("PS1_BASELINE_FRAME_MATCH",match < 0.1)
for mode in ("smooth","affine"):
 log=(p/("overlay_"+mode+"_runtime.log")).read_text(errors="replace")
 results=re.findall(r"\[PERF TEST\] RESULT frames=5000[^\n]*",log)
 print("BENCH",mode,results[-1] if results else "MISSING")
w=540
h=round(a["smooth","after"].height*w/a["smooth","after"].width)
canvas=Image.new("RGB",(2*w,2*(h+24)))
for i,(mode,part) in enumerate((("smooth","before"),("affine","before"),("smooth","after"),("affine","after"))):
 x=(i%2)*w;y=(i//2)*(h+24)
 ImageDraw.Draw(canvas).text((x+8,y+4),f"{mode} {part}",fill="white")
 canvas.paste(a[mode,part].resize((w,h)),(x,y+24))
o=p/"overlay_sameframe_PS1_vs_GPU_affine_20261011.jpg"
canvas.save(o,quality=83,optimize=True)
print("QA_IMAGE",o)
