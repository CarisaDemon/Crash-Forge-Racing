from pathlib import Path
import shutil
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
target=root/"game"/"RenderBucket"/"assembly_lane_clip.inc"
b=root/"backups"/"assembly_lane_world_recenter_20261009"
b.mkdir(parents=True,exist_ok=True)
shutil.copy2(target,b/target.name)
s=target.read_text(encoding="utf-8")
a="""    const float size[3]={
        mesh->extent[0]*(1000.0f/4096.0f),
        mesh->extent[1]*(1000.0f/4096.0f),
        mesh->extent[2]*(1000.0f/4096.0f)
    };"""
z=a+"""
    /* A lightweight verification trace: confirms that the actual test build
       takes this presentation path with the recentered world and camera. */
    static unsigned int assemblyDrawCount=0;
    ++assemblyDrawCount;
    if (assemblyDrawCount==1 || (assemblyDrawCount%2500)==0)
        Platform_Log("[CTR AssemblyLane] render active frame=%u cam=(%.0f,%.0f,%.0f) origin=(%.0f,%.0f,%.0f) faces=%d\\n",
                     assemblyDrawCount,cam[0],cam[1],cam[2],
                     origin[0],origin[1],origin[2],mesh->triangleCount);
"""
assert s.count(a)==1
s=s.replace(a,z)
target.write_text(s,encoding="utf-8",newline="")
print("LOG_INSTRUMENTATION_OK",target,"BACKUP",b/target.name)
