from pathlib import Path
p=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\game\RenderBucket\RenderBucket_QueueExecute.c")
s=p.read_text(encoding="utf-8")
a="static void RenderBucket_DrawObj(struct RenderBucketDrawContext *ctx, const struct NativeObjMesh *mesh)"
b='#include "assembly_lane_clip.inc"\n\n'+a
assert s.count(a)==1
s=s.replace(a,b,1)
a='    const MATRIX *mvp = &ctx->idpp->mvp;\n#if defined(CTR_NATIVE)\n    if (isCustomTrack && ctx->pb != NULL)'
b=('    /* Large static tracks require camera-space clipping before 16-bit GTE. */\n'
   '#if defined(CTR_NATIVE)\n'
   '    if (isCustomTrack && ctx->pb != NULL)\n'
   '    {\n'
   '        RenderBucket_DrawAssemblyLaneClipped(ctx, mesh);\n'
   '        return;\n'
   '    }\n'
   '#endif\n'
   '    const MATRIX *mvp = &ctx->idpp->mvp;\n'
   '#if defined(CTR_NATIVE)\n'
   '    if (isCustomTrack && ctx->pb != NULL)')
assert s.count(a)==1
s=s.replace(a,b,1)
p.write_text(s,encoding="utf-8",newline="")
print("PATCHED",p,"NEW_SIZE",p.stat().st_size)
