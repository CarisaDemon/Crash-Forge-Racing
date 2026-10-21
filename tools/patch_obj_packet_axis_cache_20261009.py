"""Per-mesh per-draw rigid OBJ packet-axis encoding cache.
Safe equivalent transformation, no change to mesh positions/UV/weights/wheels.
"""
from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
src=root/'game'/'RenderBucket'/'RenderBucket_QueueExecute.c'
bdir=root/'backups'/'obj_packet_axis_cache_20261009'
bdir.mkdir(parents=True,exist_ok=True)
raw=src.read_bytes();safe=bdir/'RenderBucket_QueueExecute.c.before'
if not safe.exists():safe.write_bytes(raw)
assert safe.read_bytes()==raw,'RenderBucket source was concurrently edited'
s=raw.decode('utf8').replace('\r\n','\n')
old='''                            cached->y16 = (s32)(s16)(cached->sxy >> 16) * 65536;
                        }
                    }

                    projectedCacheEntry[j] = cached;'''
new='''                            cached->y16 = (s32)(s16)(cached->sxy >> 16) * 65536;
                        }
                        /* Projected OBJ positions are shared by many faces:
                         * quantize screen X/Y once when the generation changes,
                         * not twice per corner of every B3 triangle. This is
                         * the same exact routine used by the old packet writer. */
                        RenderBucket_EncodeProjectionAxis(
                            cached->x16, &cached->packetX, &cached->packetXFrac);
                        RenderBucket_EncodeProjectionAxis(
                            cached->y16, &cached->packetY, &cached->packetYFrac);
                    }

                    projectedCacheEntry[j] = cached;'''
assert s.count(old)==1,('miss path',s.count(old))
s=s.replace(old,new,1)
old='''                    RenderBucket_EncodeProjectionAxis(
                        projectedCacheEntry[j]->x16,
                        xy[j][0], &packet->xyFrac[j][0]);
                    RenderBucket_EncodeProjectionAxis(
                        projectedCacheEntry[j]->y16,
                        xy[j][1], &packet->xyFrac[j][1]);
                    packet->depth[j] = projectedCacheEntry[j]->depth;'''
new='''                    const struct NativeObjProjectedVertex *cached =
                        projectedCacheEntry[j];
                    *xy[j][0] = cached->packetX;
                    *xy[j][1] = cached->packetY;
                    packet->xyFrac[j][0] = cached->packetXFrac;
                    packet->xyFrac[j][1] = cached->packetYFrac;
                    packet->depth[j] = cached->depth;'''
assert s.count(old)==1,('packet path',s.count(old))
s=s.replace(old,new,1)
src.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('OBJ_RIGID_PACKET_AXIS_CACHE_PATCHED',src)
print('BACKUP_SHA256',hashlib.sha256(raw).hexdigest())
print('NEW_SHA256',hashlib.sha256(src.read_bytes()).hexdigest())
print('VISUALS_UNCHANGED_BY_CONSTRUCTION: same axis quantization cached, no wheel/body-patch changes')
