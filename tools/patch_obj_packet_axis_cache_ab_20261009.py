"""Native OBJ packet-coordinate cache with exact A/B runtime switch.
The mutation is default-enabled ONLY in the compiled candidate. Disable by
creating debug/obj_packet_axis_cache.disable before launching the game.
"""
from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
src=root/'game'/'RenderBucket'/'RenderBucket_QueueExecute.c'
bk=root/'backups'/'obj_packet_axis_cache_ab_20261009'
bk.mkdir(parents=True,exist_ok=True)
raw=src.read_bytes()
copy=bk/'RenderBucket_QueueExecute.c.before'
if not copy.exists():copy.write_bytes(raw)
assert copy.read_bytes()==raw,'Concurrent RenderBucket changes'
s=raw.decode('utf8').replace('\r\n','\n')
def patch(old,new):
 global s
 assert s.count(old)==1,(old[:100],s.count(old))
 s=s.replace(old,new,1)
patch('''    /* Emit native texture bindings inside the ordering table so each triangle
     * retains the game's viewport, track occlusion and draw ordering. */
    for (int i = 0; i < mesh->triangleCount; ++i) {''',
'''#if defined(CTR_NATIVE)
    /* One-time A/B toggle, checked once per process instead of per face.
     * Mode disabled uses byte-for-byte the previous per-triangle quantizer. */
    static int packetCacheChecked,packetCacheEnabled=1;
    if (!packetCacheChecked)
    {
        FILE *disable=fopen("debug/obj_packet_axis_cache.disable","rb");
        if (disable) {packetCacheEnabled=0;fclose(disable);}
        packetCacheChecked=1;
    }
#endif
    /* Emit native texture bindings inside the ordering table so each triangle
     * retains the game's viewport, track occlusion and draw ordering. */
    for (int i = 0; i < mesh->triangleCount; ++i) {''')
patch('''                            cached->y16 = (s32)(s16)(cached->sxy >> 16) * 65536;
                        }
                    }

                    projectedCacheEntry[j] = cached;''',
'''                            cached->y16 = (s32)(s16)(cached->sxy >> 16) * 65536;
                        }
                        if (packetCacheEnabled)
                        {
                            RenderBucket_EncodeProjectionAxis(
                                cached->x16,&cached->packetX,&cached->packetXFrac);
                            RenderBucket_EncodeProjectionAxis(
                                cached->y16,&cached->packetY,&cached->packetYFrac);
                        }
                    }

                    projectedCacheEntry[j] = cached;''')
patch('''                    RenderBucket_EncodeProjectionAxis(
                        projectedCacheEntry[j]->x16,
                        xy[j][0], &packet->xyFrac[j][0]);
                    RenderBucket_EncodeProjectionAxis(
                        projectedCacheEntry[j]->y16,
                        xy[j][1], &packet->xyFrac[j][1]);
                    packet->depth[j] = projectedCacheEntry[j]->depth;''',
'''                    if (packetCacheEnabled)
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
                            projectedCacheEntry[j]->x16,xy[j][0],
                            &packet->xyFrac[j][0]);
                        RenderBucket_EncodeProjectionAxis(
                            projectedCacheEntry[j]->y16,xy[j][1],
                            &packet->xyFrac[j][1]);
                    }
                    packet->depth[j] = projectedCacheEntry[j]->depth;''')
out=s.replace('\n','\r\n').encode('utf8')
src.write_bytes(out)
print('OBJ_AXIS_CACHE_A_B_PATCHED',src)
print('BACKUP_SHA256',hashlib.sha256(raw).hexdigest())
print('NEW_SHA256',hashlib.sha256(out).hexdigest())
print('RUNTIME_SWITCH=debug/obj_packet_axis_cache.disable ; when absent cache enabled')
