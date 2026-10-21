from pathlib import Path
from PIL import Image,ImageChops,ImageStat,ImageDraw
import re,statistics,csv,sys
p=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010\debug\qa_sweeps")
modes=("retail_3lod_A","gpu_3lod_B")
stats={}
imgs={}
for mode in modes:
 runtime=p/(mode+".log")
 assert runtime.exists(),runtime
 log=runtime.read_text(errors="replace")
 res=re.findall(r"\[PERF TEST\] RESULT frames=5000[^\r\n]*",log)
 assert res,mode+" did not finish 5000 frames"
 print("BENCH_RESULT",mode,res[-1])
 if mode=="gpu_3lod_B":
  matches=re.findall(r"\[LEVEL PC GPU\] multiLOD requests=[^\r\n]*",log)
  print("MULTILOD_SELECTED_STATS",matches[-4:] if matches else "NO_SELECT_STATS")
  assert "conservative 3-LOD static VBO" in log,"LOD selector not activated"
  assert "static VBO uploaded" in log,"VBO never uploaded"
 for part in ("before","after"):
  path=p/(mode+"_"+part+".ppm")
  imgs[(mode,part)]=Image.open(path).convert("RGB")
 assert imgs[mode,"before"].size==imgs[mode,"after"].size
 d=ImageChops.difference(imgs[mode,"before"],imgs[mode,"after"])
 print("SAMEFRAME_ENDSCENE_DELTA",mode,"pixels",sum(1 for x in d.convert("L").getdata() if x>5))
def metric(a,b,name):
 d=ImageChops.difference(a,b)
 px=d.convert("L").point(lambda v:255 if v>=5 else 0).histogram()[255]
 print("PIXEL_DIFF",name,"gt5",px,"pct",round(100*px/(a.width*a.height),3),"meanRGB",[round(x,3) for x in ImageStat.Stat(d).mean],"bbox",d.getbbox())
 return d
retail=imgs["retail_3lod_A","after"];gpu=imgs["gpu_3lod_B","after"]
diff=metric(retail,gpu,"retail_vs_gpu_different_runs_not_exact_parity")
# The replay camera is not necessarily deterministic; present as informative QA only.
width=560;height=round(retail.height*width/retail.width)
canvas=Image.new("RGB",(width*3,height+26))
for i,(label,im) in enumerate((("Retail PS1",retail),("GPU three cached LOD",gpu),("Absolute color difference",diff))):
 ImageDraw.Draw(canvas).text((i*width+10,5),label,fill="white")
 canvas.paste(im.resize((width,height)),(i*width,26))
out=p/"CFR_3LOD_retail_vs_GPU_20261011.jpg"
canvas.save(out,quality=86,optimize=True)
print("VISUAL_REPORT",out)
