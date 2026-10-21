"""Reuse exactly quantized B3 packet axes for rigid OBJ vertices, marker ON only."""
from pathlib import Path
import hashlib,shutil
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
src=root/'game/RenderBucket/RenderBucket_QueueExecute.c'
raw=src.read_bytes()
oldsha=hashlib.sha256(raw).hexdigest()
assert oldsha=='492657898f2d528f6951698fb95b339f0ba8138a1ebeead8cc3a129262fa2cd0', 'Concurrent source change: '+oldsha
assert b'ObjPacketAxisCacheQaEnabled' not in raw
assert b'\r\n' in raw
nl=b'\r\n'
def enc(s):return s.encode('ascii').replace(b'\n',nl)
def patch_region(content,old,new):
 o=enc(old);n=enc(new)
 assert content.count(o)==1,'Need exact anchor once, found '+str(content.count(o))+' '+old[:95]
 return content.replace(o,n,1)
start=raw.index(b'static void RenderBucket_DrawObj(')
end=raw.index(b'static void RenderBucket_UpdateVanillaSeatOffset(',start)
region=raw[start:end]
old='''    /* Emit native texture bindings inside the ordering table so each triangle
     * retains the game's viewport, track occlusion and draw ordering. */
    for (int i = 0; i < mesh->triangleCount; ++i) {'''
new='''#if defined(CTR_NATIVE)
    /* Optional benchmark-only packet encoding cache; absent marker means
     * byte-for-byte original branch / GTE pipeline on production builds. */
    static int packetCacheChecked,packetCacheEnabled;
    if (!packetCacheChecked)
    {
        FILE *marker=fopen("debug/obj_packet_axis_cache.enable","rb");
        packetCacheEnabled=(marker!=NULL);
        if(marker)fclose(marker);
        packetCacheChecked=1;
        if(packetCacheEnabled)Platform_Log("[OBJ AXIS CACHE QA] ON\\\\n");
    }
#endif
    /* Emit native texture bindings inside the ordering table so each triangle
     * retains the game's viewport, track occlusion and draw ordering. */
    for (int i = 0; i < mesh->triangleCount; ++i) {'''
region=patch_region(region,old,new)
old='''                            cached->y16 = (s32)(s16)(cached->sxy >> 16) * 65536;
                        }
                    }

                    projectedCacheEntry[j] = cached;'''
new='''                            cached->y16 = (s32)(s16)(cached->sxy >> 16) * 65536;
                        }
                        if (packetCacheEnabled)
                        {
                            RenderBucket_EncodeProjectionAxis(
                                cached->x16,&cached->packetX,&cached->packetXFrac);
                            RenderBucket_EncodeProjectionAxis(
                                cached->y16,&cached->packetY,&cached->packetYFrac);
                        }
                    }

                    projectedCacheEntry[j] = cached;'''
region=patch_region(region,old,new)
old='''                    RenderBucket_EncodeProjectionAxis(
                        projectedCacheEntry[j]->x16,
                        xy[j][0], &packet->xyFrac[j][0]);
                    RenderBucket_EncodeProjectionAxis(
                        projectedCacheEntry[j]->y16,
                        xy[j][1], &packet->xyFrac[j][1]);
                    packet->depth[j] = projectedCacheEntry[j]->depth;'''
new='''                    if(packetCacheEnabled)
                    {
                        const struct NativeObjProjectedVertex *cached=projectedCacheEntry[j];
                        *xy[j][0]=cached->packetX;
                        *xy[j][1]=cached->packetY;
                        packet->xyFrac[j][0]=cached->packetXFrac;
                        packet->xyFrac[j][1]=cached->packetYFrac;
                    }
                    else
                    {
                        RenderBucket_EncodeProjectionAxis(
                            projectedCacheEntry[j]->x16, xy[j][0],
                            &packet->xyFrac[j][0]);
                        RenderBucket_EncodeProjectionAxis(
                            projectedCacheEntry[j]->y16, xy[j][1],
                            &packet->xyFrac[j][1]);
                    }
                    packet->depth[j] = projectedCacheEntry[j]->depth;'''
region=patch_region(region,old,new)
patched=raw[:start]+region+raw[end:]
assert len(patched)>len(raw)
bk=root/'backups'/'obj_packet_axis_qa_20261009'
bk.mkdir(parents=True,exist_ok=True)
orig=bk/'RenderBucket_QueueExecute.c.before'
assert not orig.exists(),'Refusing overwrite of backup'
shutil.copy2(src,orig)
assert orig.read_bytes()==raw
src.write_bytes(patched)
print('OBJ_PACKET_AXIS_QA_PATCHED','BEFORE',oldsha,'AFTER',hashlib.sha256(patched).hexdigest(),'BACKUP',orig,flush=True)
