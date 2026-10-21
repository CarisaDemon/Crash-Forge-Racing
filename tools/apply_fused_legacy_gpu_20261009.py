from pathlib import Path
import hashlib
root = Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
source = root / "platform" / "native_gpu.c"
backup_dir = root / "backups" / "native_gpu_fused_20261009"
backup_dir.mkdir(parents=True, exist_ok=True)
backup_file = backup_dir / "native_gpu_BEFORE.c"
original = source.read_bytes()
if not backup_file.exists():
    backup_file.write_bytes(original)
assert backup_file.read_bytes() == original, "Refusing patch: backup differs from current source"
print("BACKUP:", backup_file)
print("BEFORE_SHA256:", hashlib.sha256(original).hexdigest())
s = original.decode("utf-8").replace("\r\n", "\n")
assert "NativeGpu_BuildTexturedPolygonFused" not in s

helper = r"""/* Native GPU decode for ordinary PS1 textured level/instance packets.
 * Packet/OT order, blend state, framebuffer feedback, texture sampling, and
 * full GTE metadata are unchanged. Only combine the redundant position, UV,
 * color and native metadata passes over each polygon into one vertex write.
 * Rollback marker (checked once at startup): debug/gpu_fused_legacy.disable
 */
internal bool NativeGpu_FusedLegacyTexturedEnabled(void)
{
	static int checked;
	static bool enabled;
	if (!checked)
	{
		FILE *marker = fopen("debug/gpu_fused_legacy.disable", "rb");
		enabled = (marker == NULL);
		if (marker != NULL) fclose(marker);
		checked = 1;
	}
	return enabled;
}

internal void NativeGpu_BuildTexturedPolygonFused(
	VERTTYPE *const *positions, const u8 *const *uvs,
	const u8 *const *colors, int vertexCount, int tpage, int clut,
	bool shadeTexOn)
{
	GrVertex *dst = &s_gpu.vertexBuffer[s_gpu.vertexIndex];
	s32 x16[4], y16[4];
	u16 depths[4];
	int allSubpixel = g_cfg_subpixelGeometry != 0;
	int allDepth = 1;
	float ofsX, ofsY;
	const short texPage = GetTPageBase(tpage);
	const u8 dither = (g_cfg_psxDithering &&
		(GET_TPAGE_DITHER(tpage) || activeDrawEnv.dtd)) ? 1 : 0;

	assert(vertexCount == 3 || vertexCount == 4);
	DrawEnvOffset(&ofsX, &ofsY);

	for (int i = 0; i < vertexCount; ++i)
	{
		GrVertex *v = &dst[i];
		VERTTYPE *xy = positions[i];
		const u8 *uv = uvs[i];
		const u8 *color = colors[i];

		/* Match MakeVertexPosition and NativeGpu_ClearVertexMetadata. */
		v->x = xy[0] + ofsX;
		v->y = xy[1] + ofsY;
		v->_p0 = 0;
		v->_p1 = 0;
		v->tcx = 0;
		v->tcy = 0;
		v->depth = 0;
		v->_depthPad = 0;

		/* Match MakeTexcoordTriangle/Quad. */
		v->page = texPage;
		v->clut = clut;
		v->u = uv[0];
		v->v = uv[1];
		v->bright = 2;
		v->dither = dither;

		/* Match MakeColourTriangle/Quad, including flat unshaded FT*. */
		v->r = shadeTexOn ? color[0] : 128;
		v->g = shadeTexOn ? color[1] : 128;
		v->b = shadeTexOn ? color[2] : 128;
		v->a = 255;

		/* Read metadata while the source PS1 packet is still alive. */
		const int meta = GetVertexPresentationMetadata(
			xy, &x16[i], &y16[i], &depths[i]);
		allSubpixel &= (meta & 1) != 0;
		allDepth &= (meta & 2) != 0;
	}

	/* Match the all-or-nothing subpixel rule (no cracked PS1 edges).
	 * Keep the original integral draw-env offset conversion, depth and
	 * 1/256-pixel quantization exactly. */
	if (g_cfg_subpixelGeometry)
	{
		if (allSubpixel)
		{
			const s32 ofsX16 = (s32)ofsX * 65536;
			const s32 ofsY16 = (s32)ofsY * 65536;
			for (int i = 0; i < vertexCount; ++i)
			{
				NativeGpu_PresentationEncodeAxisFixed(
					x16[i] + ofsX16, &dst[i].x, &dst[i]._p0);
				NativeGpu_PresentationEncodeAxisFixed(
					y16[i] + ofsY16, &dst[i].y, &dst[i]._p1);
			}
			NativeGpu_RecordSubpixelPrimitive(1);
		}
		else
		{
			NativeGpu_RecordSubpixelPrimitive(0);
		}
	}

	if (allDepth)
	{
		for (int i = 0; i < vertexCount; ++i)
			dst[i].depth = depths[i];
	}
}

"""
anchor = "internal int ProcessFlatPoly(P_TAG *polyTag)\n"
assert s.count(anchor) == 1
s = s.replace(anchor, helper + anchor, 1)

def patch(original_part, replacement, name):
    global s
    n = s.count(original_part)
    if n != 1:
        raise RuntimeError(name + " expected one match, got " + str(n))
    s=s.replace(original_part,replacement,1)
    print("PATCHED:", name)

patch("""\t\t\tMakeVertexTriangle(firstVertex, &poly->x0, &poly->x1, &poly->x2);
\t\t\tMakeTexcoordTriangle(firstVertex, &poly->u0, &poly->u1, &poly->u2, poly->tpage, poly->clut,
\t\t\t                     GET_TPAGE_DITHER(activeDrawEnv.tpage) || activeDrawEnv.dtd);
\t\t\tMakeColourTriangle(firstVertex, shadeTexOn, &poly->r0, &poly->r0, &poly->r0);""",
"""\t\t\tif (NativeGpu_FusedLegacyTexturedEnabled())
\t\t\t{
\t\t\t\tNativeGpu_BuildTexturedPolygonFused(
\t\t\t\t\t(VERTTYPE *[3]){ &poly->x0, &poly->x1, &poly->x2 },
\t\t\t\t\t(const u8 *[3]){ &poly->u0, &poly->u1, &poly->u2 },
\t\t\t\t\t(const u8 *[3]){ &poly->r0, &poly->r0, &poly->r0 },
\t\t\t\t\t3, poly->tpage, poly->clut, shadeTexOn);
\t\t\t}
\t\t\telse
\t\t\t{
\t\t\t\tMakeVertexTriangle(firstVertex, &poly->x0, &poly->x1, &poly->x2);
\t\t\t\tMakeTexcoordTriangle(firstVertex, &poly->u0, &poly->u1, &poly->u2, poly->tpage, poly->clut,
\t\t\t\t                     GET_TPAGE_DITHER(activeDrawEnv.tpage) || activeDrawEnv.dtd);
\t\t\t\tMakeColourTriangle(firstVertex, shadeTexOn, &poly->r0, &poly->r0, &poly->r0);
\t\t\t}""", "FT3")

patch("""\t\tMakeVertexQuad(firstVertex, &poly->x0, &poly->x1, &poly->x3, &poly->x2);
\t\tMakeTexcoordQuad(firstVertex, &poly->u0, &poly->u1, &poly->u3, &poly->u2, poly->tpage, poly->clut,
\t\t                 GET_TPAGE_DITHER(activeDrawEnv.tpage) || activeDrawEnv.dtd);
\t\tMakeColourQuad(firstVertex, shadeTexOn, &poly->r0, &poly->r0, &poly->r0, &poly->r0);

\t\tTriangulateQuad();""",
"""\t\tif (NativeGpu_FusedLegacyTexturedEnabled())
\t\t{
\t\t\tNativeGpu_BuildTexturedPolygonFused(
\t\t\t\t(VERTTYPE *[4]){ &poly->x0, &poly->x1, &poly->x3, &poly->x2 },
\t\t\t\t(const u8 *[4]){ &poly->u0, &poly->u1, &poly->u3, &poly->u2 },
\t\t\t\t(const u8 *[4]){ &poly->r0, &poly->r0, &poly->r0, &poly->r0 },
\t\t\t\t4, poly->tpage, poly->clut, shadeTexOn);
\t\t}
\t\telse
\t\t{
\t\t\tMakeVertexQuad(firstVertex, &poly->x0, &poly->x1, &poly->x3, &poly->x2);
\t\t\tMakeTexcoordQuad(firstVertex, &poly->u0, &poly->u1, &poly->u3, &poly->u2, poly->tpage, poly->clut,
\t\t\t                 GET_TPAGE_DITHER(activeDrawEnv.tpage) || activeDrawEnv.dtd);
\t\t\tMakeColourQuad(firstVertex, shadeTexOn, &poly->r0, &poly->r0, &poly->r0, &poly->r0);
\t\t}

\t\tTriangulateQuad();""", "FT4")

patch("""\t\tMakeVertexTriangle(firstVertex, &poly->x0, &poly->x1, &poly->x2);
\t\tMakeTexcoordTriangle(firstVertex, &poly->u0, &poly->u1, &poly->u2, poly->tpage, poly->clut, GET_TPAGE_DITHER(activeDrawEnv.tpage) || activeDrawEnv.dtd);
\t\tMakeColourTriangle(firstVertex, shadeTexOn, &poly->r0, &poly->r1, &poly->r2);""",
"""\t\tif (NativeGpu_FusedLegacyTexturedEnabled())
\t\t{
\t\t\tNativeGpu_BuildTexturedPolygonFused(
\t\t\t\t(VERTTYPE *[3]){ &poly->x0, &poly->x1, &poly->x2 },
\t\t\t\t(const u8 *[3]){ &poly->u0, &poly->u1, &poly->u2 },
\t\t\t\t(const u8 *[3]){ &poly->r0, &poly->r1, &poly->r2 },
\t\t\t\t3, poly->tpage, poly->clut, shadeTexOn);
\t\t}
\t\telse
\t\t{
\t\t\tMakeVertexTriangle(firstVertex, &poly->x0, &poly->x1, &poly->x2);
\t\t\tMakeTexcoordTriangle(firstVertex, &poly->u0, &poly->u1, &poly->u2, poly->tpage, poly->clut, GET_TPAGE_DITHER(activeDrawEnv.tpage) || activeDrawEnv.dtd);
\t\t\tMakeColourTriangle(firstVertex, shadeTexOn, &poly->r0, &poly->r1, &poly->r2);
\t\t}""", "GT3")

patch("""\t\tMakeVertexQuad(firstVertex, &poly->x0, &poly->x1, &poly->x3, &poly->x2);
\t\tMakeTexcoordQuad(firstVertex, &poly->u0, &poly->u1, &poly->u3, &poly->u2, poly->tpage, poly->clut,
\t\t                 GET_TPAGE_DITHER(activeDrawEnv.tpage) || activeDrawEnv.dtd);
\t\tMakeColourQuad(firstVertex, shadeTexOn, &poly->r0, &poly->r1, &poly->r3, &poly->r2);

\t\tTriangulateQuad();""",
"""\t\tif (NativeGpu_FusedLegacyTexturedEnabled())
\t\t{
\t\t\tNativeGpu_BuildTexturedPolygonFused(
\t\t\t\t(VERTTYPE *[4]){ &poly->x0, &poly->x1, &poly->x3, &poly->x2 },
\t\t\t\t(const u8 *[4]){ &poly->u0, &poly->u1, &poly->u3, &poly->u2 },
\t\t\t\t(const u8 *[4]){ &poly->r0, &poly->r1, &poly->r3, &poly->r2 },
\t\t\t\t4, poly->tpage, poly->clut, shadeTexOn);
\t\t}
\t\telse
\t\t{
\t\t\tMakeVertexQuad(firstVertex, &poly->x0, &poly->x1, &poly->x3, &poly->x2);
\t\t\tMakeTexcoordQuad(firstVertex, &poly->u0, &poly->u1, &poly->u3, &poly->u2, poly->tpage, poly->clut,
\t\t\t                 GET_TPAGE_DITHER(activeDrawEnv.tpage) || activeDrawEnv.dtd);
\t\t\tMakeColourQuad(firstVertex, shadeTexOn, &poly->r0, &poly->r1, &poly->r3, &poly->r2);
\t\t}

\t\tTriangulateQuad();""", "GT4")
# sanity before source write
assert s.count("NativeGpu_BuildTexturedPolygonFused(") == 5
assert s.count("NativeGpu_FusedLegacyTexturedEnabled()") == 4
assert s.count("TriangulateQuad();") >= 7
source.write_bytes(s.replace("\n","\r\n").encode("utf-8"))
print("NEW_SHA256:", hashlib.sha256(source.read_bytes()).hexdigest())
print("SOURCE_PATCHED: no gameplay started")
