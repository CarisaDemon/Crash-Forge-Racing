from pathlib import Path

root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
p=root/"platform/native_obj.c"
s=p.read_text(encoding="utf-8")

old='''    c->mesh.userScale = 1.0f;
    c->mesh.userOffset[0] = 0.0f;
    c->mesh.userOffset[1] = 0.0f;
    c->mesh.userOffset[2] = 0.0f;
    Obj_PrepareRenderCache(&c->mesh);

    SDL_Log("OBJ track %s: ready (%d triangles)", slug, c->mesh.triangleCount);
'''
new='''    /* Assembly Lane was authored in much smaller N-Gage units. The OBJ is
       pre-scaled enough to fit the legacy ModelHeader limits, then expanded
       here in native space. 4x keeps the whole course inside signed 16-bit
       CTR world coordinates while making kart/road proportions sensible. */
    c->mesh.userScale =
        !SDL_strcasecmp(slug, "assembly_lane") ? 4.0f : 1.0f;
    c->mesh.userOffset[0] = 0.0f;
    c->mesh.userOffset[1] = 0.0f;
    c->mesh.userOffset[2] = 0.0f;
    Obj_PrepareRenderCache(&c->mesh);

    SDL_Log("OBJ track %s: ready (%d triangles, scale=%.2f)",
            slug, c->mesh.triangleCount, c->mesh.userScale);
'''
if old not in s: raise SystemExit("track scale block not found")
s=s.replace(old,new,1)

old='''    /* Source start stripe center is roughly (-2338.5, 0, -336.5).
       With the 0.008 preprocessing scale and the native OBJ model scale this
       lands around (-4640, 0, -668) in CTR world units. Start a little behind
       the line, facing +X. */
    if (x) *x = -4860;
    if (y) *y = 128;
    if (z) *z = -668;
'''
new='''    /* Source start stripe center is roughly (-2338.5, 0, -336.5).
       Assembly Lane is rendered at 4x native track scale. Spawn one short kart
       length before the stripe, directly above the verified solid Tex7 road. */
    if (x) *x = -19440;
    if (y) *y = 96;
    if (z) *z = -2672;
'''
if old not in s: raise SystemExit("spawn block not found")
s=s.replace(old,new,1)

repls={
'    const int finishX = -4640;':'    const int finishX = -18560;',
'    const int finishZ = -668;':'    const int finishZ = -2672;',
'    const int finishHalfWidthZ = 230;':'    const int finishHalfWidthZ = 920;',
'        if (state->stage == 0 && x > -3200)':'        if (state->stage == 0 && x > -12800)',
'        if (state->stage == 1 && z < -5000)':'        if (state->stage == 1 && z < -20000)',
'        if (state->stage == 2 && x < -6100)':'        if (state->stage == 2 && x < -24400)',
'        if (state->stage == 3 && z > -2300)':'        if (state->stage == 3 && z > -9200)',
}
for a,b in repls.items():
    if a not in s: raise SystemExit(f"missing progress token: {a}")
    s=s.replace(a,b,1)

p.write_text(s,encoding="utf-8")

p=root/"game/COLL.c"
s=p.read_text(encoding="utf-8")
old='''	if (d->posCurr.y < CTR_MipsSll(CTR_MipsSubLo(level->ptr_mesh_info->bspRoot->box.min.y, 0x40), 8))
	{
		d->collisionFlags |= DRIVER_COLL_FLAG_MASK_GRAB_REQUEST;
	}
'''
new='''#if defined(CTR_NATIVE)
	/* The temporary TT shell still owns Crash Cove's BSP bounds. Those bounds
	   are meaningless for Assembly Lane and can request a mask grab even while
	   the kart is standing on valid custom geometry. */
	if (!NativeObj_CustomTrack_IsActive() &&
	    d->posCurr.y < CTR_MipsSll(CTR_MipsSubLo(level->ptr_mesh_info->bspRoot->box.min.y, 0x40), 8))
#else
	if (d->posCurr.y < CTR_MipsSll(CTR_MipsSubLo(level->ptr_mesh_info->bspRoot->box.min.y, 0x40), 8))
#endif
	{
		d->collisionFlags |= DRIVER_COLL_FLAG_MASK_GRAB_REQUEST;
	}
'''
if old not in s: raise SystemExit("retail bottom mask block not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")

p=root/"game/Vehicle/VehBirth.c"
s=p.read_text(encoding="utf-8")
old='''		NativeObj_CustomTrack_VerticalProbe(
		    posBottom.x, posTop.y, posBottom.y, posBottom.z, sps);
'''
new='''		{
			int customProbeHit = NativeObj_CustomTrack_VerticalProbe(
			    posBottom.x, posTop.y, posBottom.y, posBottom.z, sps);
			SDL_Log(
			    "Custom track spawn probe: hit=%d requested=(%d,%d,%d) resolved=(%d,%d,%d)",
			    customProbeHit,
			    posBottom.x, posBottom.y, posBottom.z,
			    sps->Union.QuadBlockColl.hitPos.x,
			    sps->Union.QuadBlockColl.hitPos.y,
			    sps->Union.QuadBlockColl.hitPos.z);
		}
'''
if old not in s: raise SystemExit("spawn probe call not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")

print("Assembly Lane scale/spawn/collision shell fixes applied")
