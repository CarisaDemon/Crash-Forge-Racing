from pathlib import Path
from PIL import Image,ImageDraw
root=Path(r"C:\Crash Team Racing\Crash Forge GPU Stage1 QA 20261010\debug\qa_sweeps")
names=("baseline_before","early_before")
imgs=[Image.open(root/(name+".ppm")).convert("RGB") for name in names]
imgs=[im.resize((900,506),Image.Resampling.LANCZOS) for im in imgs]
sheet=Image.new("RGB",(1800,540),(10,10,10))
d=ImageDraw.Draw(sheet)
for i,im in enumerate(imgs):
 sheet.paste(im,(900*i,34))
 d.text((900*i+12,10),names[i],fill=(255,255,255))
out=root/"baseline_vs_early_same_checkpoint.jpg"
sheet.save(out,quality=88)
print(out)
