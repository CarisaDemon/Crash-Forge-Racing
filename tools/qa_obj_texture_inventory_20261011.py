"""Non-mutating material texture inventory for Crash Forge OBJ mod atlas decisions."""
from pathlib import Path
from collections import defaultdict
from PIL import Image
root=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods")
output=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\tests\b3_split_profile_20261011\texture_inventory.txt")
rows=[]
for category in ("racers","karts","wheels"):
    base=root/category
    if not base.is_dir():continue
    group=defaultdict(list)
    for f in base.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in (".png",".jpg",".jpeg",".bmp",".tga",".webp"):continue
        try:
            with Image.open(f) as im:w,h=im.size
        except Exception:continue
        try:sub=f.relative_to(base).parts[0]
        except ValueError:sub="<root>"
        group[sub].append((w,h,f.name,f.stat().st_size))
    rows.append(f"CATEGORY {category} mods={len(group)}")
    for name,items in sorted(group.items()):
        over256=sum(w>256 or h>256 for w,h,_,_ in items)
        over2048=sum(w>2048 or h>2048 for w,h,_,_ in items)
        horizontal=sum(w+4 for w,h,_,_ in items)
        estimated=max((h for w,h,_,_ in items),default=0)
        high=sorted(items,key=lambda t:t[0]*t[1],reverse=True)[:5]
        rows.append(f"MOD {name} images={len(items)} >256={over256} >2048={over2048} horizontal_px={horizontal} max_h={estimated} top="+", ".join(f"{n}:{w}x{h}" for w,h,n,_ in high))
output.parent.mkdir(parents=True,exist_ok=True)
output.write_text("\n".join(rows)+"\n",encoding="utf-8")
print("\n".join(rows)[:8500],flush=True)
print("REPORT",output,flush=True)
