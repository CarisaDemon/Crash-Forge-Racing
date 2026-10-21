"""Experimental cache of rotated OBJ wheel GTE projections (x86), strictly opt-in."""
from pathlib import Path
import hashlib, shutil
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
obj=root/'platform/native_obj.c'
draw=root/'game/RenderBucket/RenderBucket_QueueExecute.c'
o=obj.read_bytes()
d=draw.read_bytes()
expecto='ab06440fffa2b5b3c9032c83f3df80c5c491bdddb68d72a9b2706164efd037d6'
expectd='492657898f2d528f6951698fb95b339f0ba8138a1ebeead8cc3a129262fa2cd0'
assert hashlib.sha256(o).hexdigest()==expecto, 'native_obj source changed: '+hashlib.sha256(o).hexdigest()
assert hashlib.sha256(d).hexdigest()==expectd, 'RenderBucket source changed: '+hashlib.sha256(d).hexdigest()
def alter(blob,old,new,at=1):
    return blob.replace(old.encode(),new.encode(),at) if blob.count(old.encode())==at else (_ for _ in ()).throw(AssertionError('expected '+str(at)+' match '+old[:100]+' found '+str(blob.count(old.encode()))))
def crlf(s): return s.replace('\n','\r\n')
# All source files here are CRLF; leave byte-exact untouched regions.
assert b'\r\n' in o and b'\r\n' in d
old=crlf('''    mesh->projectionCache = calloc((size_t)mesh->positionCount, sizeof(*mesh->projectionCache));
    if (mesh->projectionCache == NULL) return 0;''')
new=crlf('''    /* Optional stress-only wheel projection cache. Four independent wheel
     * groups must never alias positions even when they share OBJ indices.
     * Retain the original first segment for all rigid (nonwheel) triangles. */
    size_t projectionSlots = 1u;
    {
        int hasWheelFaces = 0;
        for (int tri = 0; tri < mesh->triangleCount; ++tri)
            if (mesh->triangles[tri].wheel >= 0 && mesh->triangles[tri].wheel < 4)
            { hasWheelFaces = 1; break; }
        if (hasWheelFaces)
        {
            FILE *flag = fopen("debug/obj_wheel_projection_cache.enable", "rb");
            if (flag != NULL)
            {
                fclose(flag);
                projectionSlots = 5u;
                Platform_Log("[OBJ WHEEL CACHE] allocated 4 wheel groups, positions=%d\\\\n",
                             mesh->positionCount);
            }
        }
    }
    mesh->projectionCache = calloc((size_t)mesh->positionCount * projectionSlots,
                                   sizeof(*mesh->projectionCache));
    if (mesh->projectionCache == NULL) return 0;''')
o=alter(o,old,new)
# Split RenderBucket into region so substitutions stay inside DrawObj only.
start=d.index(b'static void RenderBucket_DrawObj(')
end=d.index(b'static void RenderBucket_UpdateVanillaSeatOffset(',start)
region=d[start:end]
old=crlf('''    unsigned int projectionGeneration = 0;
    if (!isBodyPatch && projectionMesh->projectionCache != NULL && projectionMesh->positionCount > 0)''')
new=crlf('''    unsigned int projectionGeneration = 0;
    static int wheelCacheChecked, wheelCacheEnabled;
    if (!wheelCacheChecked)
    {
        FILE *flag = fopen("debug/obj_wheel_projection_cache.enable", "rb");
        wheelCacheEnabled = (flag != NULL);
        if (flag) fclose(flag);
        wheelCacheChecked = 1;
    }
    if (!isBodyPatch && projectionMesh->projectionCache != NULL && projectionMesh->positionCount > 0)''')
region=alter(region,old,new)
old=crlf('''            memset(projectionMesh->projectionCache, 0,
                   (size_t)projectionMesh->positionCount * sizeof(*projectionMesh->projectionCache));''')
new=crlf('''            memset(projectionMesh->projectionCache, 0,
                   (size_t)projectionMesh->positionCount *
                   ((wheelCacheEnabled && projectionMesh->wheelMask) ? 5u : 1u) *
                   sizeof(*projectionMesh->projectionCache));''')
region=alter(region,old,new)
old=crlf('''        if (wheel < 0 && !isBodyPatch && projectionGeneration != 0)
        {
            usedRigidProjectionCache = 1;''')
new=crlf('''        if (!isBodyPatch && projectionGeneration != 0 &&
            (wheel < 0 || (wheel >= 0 && wheel < 4 &&
             wheelCacheEnabled && (mesh->wheelMask & (1u << wheel)))))
        {
            usedRigidProjectionCache = 1;''')
region=alter(region,old,new)
old=crlf('''                    struct NativeObjProjectedVertex *cached =
                        &projectionMesh->projectionCache[t->v[j].projectionIndex];

                    if (cached->generation != projectionGeneration)''')
new=crlf('''                    const size_t cacheIndex = (size_t)t->v[j].projectionIndex +
                        (wheel >= 0 ? (size_t)(wheel + 1) *
                                      (size_t)projectionMesh->positionCount : 0u);
                    struct NativeObjProjectedVertex *cached =
                        &projectionMesh->projectionCache[cacheIndex];

                    if (wheel >= 0)
                    {
                        static unsigned int wheelLookups, wheelHits;
                        ++wheelLookups;
                        wheelHits += (cached->generation == projectionGeneration);
                        if (wheelLookups == 500000u)
                        {
                            Platform_Log("[OBJ WHEEL CACHE] lookups=%u hits=%u\\\\n",
                                         wheelLookups, wheelHits);
                            wheelLookups = wheelHits = 0;
                        }
                    }
                    if (cached->generation != projectionGeneration)''')
region=alter(region,old,new)
needle=crlf('''#if defined(CTR_NATIVE)
                        if (isCustomTrack && ctx->pb != NULL)
                        {
                            const float worldX =''')
replacement=crlf('''#if defined(CTR_NATIVE)
                        if (wheel >= 0)
                        {
                            const float *center = mesh->wheels[wheel].center;
                            x = t->v[j].p[0];
                            y = t->v[j].p[1];
                            z = t->v[j].p[2];

                            if (angles[wheel] != 0.0f)
                            {
                                const float dy = y * mesh->authPerNorm[1] - center[1];
                                const float dz = z * mesh->authPerNorm[2] - center[2];
                                y = (center[1] + dy * cosine[wheel] - dz * sine[wheel]) * mesh->normPerAuth[1];
                                z = (center[2] + dy * sine[wheel] + dz * cosine[wheel]) * mesh->normPerAuth[2];
                            }
                            if ((wheel < 2) && (steerAngle != 0.0f))
                            {
                                const float dx = x * mesh->authPerNorm[0] - center[0];
                                const float dz = z * mesh->authPerNorm[2] - center[2];
                                x = (center[0] + dx * steerCos + dz * steerSin) * mesh->normPerAuth[0];
                                z = (center[2] - dx * steerSin + dz * steerCos) * mesh->normPerAuth[2];
                            }
                            x = (x * mesh->userScale + drawOffsetScaled[0]) * attachedScale[0];
                            y = (y * mesh->userScale + drawOffsetScaled[1]) * attachedScale[1];
                            z = (z * mesh->userScale + drawOffsetScaled[2]) * attachedScale[2];
                        }
                        else if (isCustomTrack && ctx->pb != NULL)
                        {
                            const float worldX =''')
assert region.count(needle.encode())==2, 'Expected cached and fallback custom-track branches'
region=region.replace(needle.encode(),replacement.encode(),1)
assert region!=d[start:end]
d=d[:start]+region+d[end:]
bk=root/'backups'/'obj_wheel_proj_cache_20261009'
bk.mkdir(parents=True,exist_ok=True)
for p,blob in ((obj,obj.read_bytes()),(draw,draw.read_bytes())):
    dest=bk/(p.name+'.before')
    assert not dest.exists(),'refuse to overwrite backup'
    shutil.copy2(p,dest)
    assert dest.read_bytes()==blob
obj.write_bytes(o)
draw.write_bytes(d)
print('OBJ_WHEEL_PROJ_PATCH_OK','obj_sha',hashlib.sha256(o).hexdigest(),
      'draw_sha',hashlib.sha256(d).hexdigest(),'backup',bk,flush=True)
