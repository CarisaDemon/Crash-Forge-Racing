"""Safe x86-native level vertex index predecode and GTE RTPT unroll.
No launcher/installed executable replacement. Idempotent and rollbackable.
"""
from pathlib import Path
import hashlib
import shutil

root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
src=root/"game"/"226"/"226_00_DrawLevelOvr1P.c"
gte=root/"platform"/"native_gte_core.c"
backup=root/"backups"/"level_native_predecode_20261009"
backup.mkdir(parents=True,exist_ok=True)
targets=[src,gte]
orig={}
for p in targets:
    raw=p.read_bytes()
    orig[p]=raw
    dest=backup/(p.name+".original")
    if not dest.exists():dest.write_bytes(raw)
    assert dest.read_bytes()==raw, "Backup mismatch for "+str(p)
    print("BACKUP",dest,"SHA256",hashlib.sha256(raw).hexdigest())

def normalized(p):
    return orig[p].decode("utf-8").replace("\r\n","\n")
def swap(s,a,b,desc):
    n=s.count(a)
    if n!=1:raise RuntimeError(desc+" expected one match, got "+str(n))
    return s.replace(a,b,1)

s=normalized(src)
anchor="static void DrawLevelOvr1P_InvalidateNativePointerCache(void)\n"
addition="""/* Native x86 level-topology predecode. The source vertex memory is NEVER
 * copied: SCVert/water animations still update the exact same live positions
 * and colors, and GTE/clipping/OT emission are unchanged. The nine index-to-
 * pointer conversions per quad are performed once per loaded mesh instead
 * of once per visible quad every frame. Invalid/out-of-range topology falls
 * back to the retail index path. Disable for A/B with
 * debug/level_compiled_vertices.disable before starting the process. */
#define DRAW_LEVEL_PREDECODE_MAX_QUADS 131072
struct DrawLevelOvr1PCompiledVertices
{
    struct LevVertex *v[9];
    u8 valid;
};
static struct DrawLevelOvr1PCompiledVertices *sDrawLevelOvr1P_CompiledVertices;
static struct QuadBlock *sDrawLevelOvr1P_CompiledQuadBase;
static struct LevVertex *sDrawLevelOvr1P_CompiledVertexBase;
static s32 sDrawLevelOvr1P_CompiledQuadCount;

static void DrawLevelOvr1P_ResetCompiledVertices(void)
{
    free(sDrawLevelOvr1P_CompiledVertices);
    sDrawLevelOvr1P_CompiledVertices = NULL;
    sDrawLevelOvr1P_CompiledQuadBase = NULL;
    sDrawLevelOvr1P_CompiledVertexBase = NULL;
    sDrawLevelOvr1P_CompiledQuadCount = 0;
}

static void DrawLevelOvr1P_CompileLevelVertices(const struct mesh_info *mesh)
{
    FILE *disableMarker;
    DrawLevelOvr1P_ResetCompiledVertices();
    if (mesh == NULL || mesh->ptrVertexArray == NULL || mesh->ptrQuadBlockArray == NULL ||
        mesh->numVertex <= 0 || mesh->numQuadBlock <= 0 ||
        mesh->numQuadBlock > DRAW_LEVEL_PREDECODE_MAX_QUADS)
        return;
    disableMarker = fopen("debug/level_compiled_vertices.disable", "rb");
    if (disableMarker != NULL)
    {
        fclose(disableMarker);
        return;
    }
    const size_t n = (size_t)mesh->numQuadBlock;
    struct DrawLevelOvr1PCompiledVertices *out =
        (struct DrawLevelOvr1PCompiledVertices *)calloc(n, sizeof(*out));
    if (out == NULL)
        return;
    for (size_t i = 0; i < n; ++i)
    {
        const struct QuadBlock *block = &mesh->ptrQuadBlockArray[i];
        int valid = 1;
        for (int j = 0; j < 9; ++j)
        {
            u32 vertexIndex = block->index[j];
            if (vertexIndex >= (u32)mesh->numVertex)
            {
                valid = 0;
                break;
            }
            out[i].v[j] = &mesh->ptrVertexArray[vertexIndex];
        }
        out[i].valid = (u8)valid;
    }
    sDrawLevelOvr1P_CompiledVertices = out;
    sDrawLevelOvr1P_CompiledQuadBase = mesh->ptrQuadBlockArray;
    sDrawLevelOvr1P_CompiledVertexBase = mesh->ptrVertexArray;
    sDrawLevelOvr1P_CompiledQuadCount = mesh->numQuadBlock;
    Platform_Log("[LEVEL NATIVE] predecoded %d quadblocks (%u bytes) - positions remain live\\\\n",
        mesh->numQuadBlock, (unsigned)(n * sizeof(*out)));
}

static struct LevVertex *const *DrawLevelOvr1P_GetCompiledBlockVertices(
    const struct LevVertex *sourceVertices, const struct QuadBlock *block)
{
    const uintptr_t start = (uintptr_t)sDrawLevelOvr1P_CompiledQuadBase;
    const uintptr_t address = (uintptr_t)block;
    uintptr_t delta;
    size_t index;
    if (sDrawLevelOvr1P_CompiledVertices == NULL ||
        sourceVertices != sDrawLevelOvr1P_CompiledVertexBase ||
        address < start)
        return NULL;
    delta = address - start;
    if ((delta % sizeof(*block)) != 0)
        return NULL;
    index = delta / sizeof(*block);
    if (index >= (size_t)sDrawLevelOvr1P_CompiledQuadCount ||
        !sDrawLevelOvr1P_CompiledVertices[index].valid)
        return NULL;
    return sDrawLevelOvr1P_CompiledVertices[index].v;
}

"""
# fix literal newline: source file needs \n in C string, not two backslashes
addition=addition.replace("live\\\\n", "live\\n")
s=swap(s,anchor,addition+anchor,"cache insertion")
s=swap(s,"""\tDrawLevelOvr1P_InvalidateNativePointerCache();
}

static u32 DrawLevelOvr1P_NativePointerCacheIndex""",
"""\tDrawLevelOvr1P_InvalidateNativePointerCache();
\tDrawLevelOvr1P_CompileLevelVertices(mesh);
}

static u32 DrawLevelOvr1P_NativePointerCacheIndex""","lifetime rebuild")
# Native predecoded references flow into the two hottest projection helpers.
list_sig="""static int DrawLevelOvr1P_ProjectListVertexTriple(struct LevVertex *vertices, const struct QuadBlock *block, struct DrawLevelOvr1PScratchVertex *projected,
                                                  int index0, int index1, int index2, enum DrawLevelOvr1PProjectedSource source)
{
\tstruct LevVertex *vertex0 = &vertices[block->index[index0]];
\tstruct LevVertex *vertex1 = &vertices[block->index[index1]];
\tstruct LevVertex *vertex2 = &vertices[block->index[index2]];"""
list_repl="""static int DrawLevelOvr1P_ProjectListVertexTriple(struct LevVertex *vertices, const struct QuadBlock *block, struct DrawLevelOvr1PScratchVertex *projected,
                                                  int index0, int index1, int index2, enum DrawLevelOvr1PProjectedSource source
#ifdef CTR_NATIVE
                                                  , struct LevVertex *const *compiled
#endif
                                                  )
{
#ifdef CTR_NATIVE
\tstruct LevVertex *vertex0 = compiled ? compiled[index0] : &vertices[block->index[index0]];
\tstruct LevVertex *vertex1 = compiled ? compiled[index1] : &vertices[block->index[index1]];
\tstruct LevVertex *vertex2 = compiled ? compiled[index2] : &vertices[block->index[index2]];
#else
\tstruct LevVertex *vertex0 = &vertices[block->index[index0]];
\tstruct LevVertex *vertex1 = &vertices[block->index[index1]];
\tstruct LevVertex *vertex2 = &vertices[block->index[index2]];
#endif"""
s=swap(s,list_sig,list_repl,"list helper signature")
list_grid="""static int DrawLevelOvr1P_ProjectListGrid(struct LevVertex *vertices, const struct QuadBlock *block, struct DrawLevelOvr1PScratchVertex *projected,
                                          enum DrawLevelOvr1PProjectedSource source, enum DrawLevelOvr1PGridSlotMode slotMode)
{
\tDrawLevelOvr1P_SetGridSlotMode(projected, slotMode);

\tif (DrawLevelOvr1P_ProjectListVertexTriple(vertices, block, projected, 0, 1, 2, source))
\t{
\t\treturn 1;
\t}

\tif (DrawLevelOvr1P_ProjectListVertexTriple(vertices, block, projected, 3, 4, 5, source))
\t{
\t\treturn 1;
\t}

\tDrawLevelOvr1P_SetActiveDrawOrderLow(block);
\treturn DrawLevelOvr1P_ProjectListVertexTriple(vertices, block, projected, 6, 7, 8, source);
}"""
list_grid_repl="""static int DrawLevelOvr1P_ProjectListGrid(struct LevVertex *vertices, const struct QuadBlock *block, struct DrawLevelOvr1PScratchVertex *projected,
                                          enum DrawLevelOvr1PProjectedSource source, enum DrawLevelOvr1PGridSlotMode slotMode)
{
#ifdef CTR_NATIVE
\tstruct LevVertex *const *compiled = DrawLevelOvr1P_GetCompiledBlockVertices(vertices, block);
#define LEVEL_PREDECODE_ARGS , compiled
#else
#define LEVEL_PREDECODE_ARGS
#endif
\tDrawLevelOvr1P_SetGridSlotMode(projected, slotMode);

\tif (DrawLevelOvr1P_ProjectListVertexTriple(vertices, block, projected, 0, 1, 2, source LEVEL_PREDECODE_ARGS))
\t{
#undef LEVEL_PREDECODE_ARGS
\t\treturn 1;
\t}

\tif (DrawLevelOvr1P_ProjectListVertexTriple(vertices, block, projected, 3, 4, 5, source LEVEL_PREDECODE_ARGS))
\t{
\t\treturn 1;
\t}

\tDrawLevelOvr1P_SetActiveDrawOrderLow(block);
\treturn DrawLevelOvr1P_ProjectListVertexTriple(vertices, block, projected, 6, 7, 8, source LEVEL_PREDECODE_ARGS);
}"""
# Preprocessor undef above happens at translation time (BAD). Instead replace after.
list_grid_repl=list_grid_repl.replace("#undef LEVEL_PREDECODE_ARGS\n\t\treturn 1;", "\t\treturn 1;")
list_grid_repl=list_grid_repl.replace("\treturn DrawLevelOvr1P_ProjectListVertexTriple(vertices, block, projected, 6, 7, 8, source LEVEL_PREDECODE_ARGS);\n}",
                                  "\tint result = DrawLevelOvr1P_ProjectListVertexTriple(vertices, block, projected, 6, 7, 8, source LEVEL_PREDECODE_ARGS);\n#undef LEVEL_PREDECODE_ARGS\n\treturn result;\n}")
s=swap(s,list_grid,list_grid_repl,"list grid")
render_sig="""static void DrawLevelOvr1P_ProjectRenderedVertexTriple(struct LevVertex *vertices, const struct QuadBlock *block, struct DrawLevelOvr1PScratchVertex *projected,
                                                       int index0, int index1, int index2, enum DrawLevelOvr1PProjectedSource source)
{
\tstruct LevVertex *vertex0 = &vertices[block->index[index0]];
\tstruct LevVertex *vertex1 = &vertices[block->index[index1]];
\tstruct LevVertex *vertex2 = &vertices[block->index[index2]];"""
render_repl="""static void DrawLevelOvr1P_ProjectRenderedVertexTriple(struct LevVertex *vertices, const struct QuadBlock *block, struct DrawLevelOvr1PScratchVertex *projected,
                                                       int index0, int index1, int index2, enum DrawLevelOvr1PProjectedSource source
#ifdef CTR_NATIVE
                                                       , struct LevVertex *const *compiled
#endif
                                                       )
{
#ifdef CTR_NATIVE
\tstruct LevVertex *vertex0 = compiled ? compiled[index0] : &vertices[block->index[index0]];
\tstruct LevVertex *vertex1 = compiled ? compiled[index1] : &vertices[block->index[index1]];
\tstruct LevVertex *vertex2 = compiled ? compiled[index2] : &vertices[block->index[index2]];
#else
\tstruct LevVertex *vertex0 = &vertices[block->index[index0]];
\tstruct LevVertex *vertex1 = &vertices[block->index[index1]];
\tstruct LevVertex *vertex2 = &vertices[block->index[index2]];
#endif"""
s=swap(s,render_sig,render_repl,"rendered helper")
render_grid="""static void DrawLevelOvr1P_ProjectRenderedGrid(struct LevVertex *vertices, const struct QuadBlock *block, struct DrawLevelOvr1PScratchVertex *projected,
                                               enum DrawLevelOvr1PProjectedSource source, enum DrawLevelOvr1PGridSlotMode slotMode)
{
\tDrawLevelOvr1P_SetGridSlotMode(projected, slotMode);
\tDrawLevelOvr1P_ProjectRenderedVertexTriple(vertices, block, projected, 0, 1, 2, source);
\tDrawLevelOvr1P_ProjectRenderedVertexTriple(vertices, block, projected, 3, 4, 5, source);
\tDrawLevelOvr1P_SetActiveDrawOrderLow(block);
\tDrawLevelOvr1P_ProjectRenderedVertexTriple(vertices, block, projected, 6, 7, 8, source);
}"""
render_grid_repl="""static void DrawLevelOvr1P_ProjectRenderedGrid(struct LevVertex *vertices, const struct QuadBlock *block, struct DrawLevelOvr1PScratchVertex *projected,
                                               enum DrawLevelOvr1PProjectedSource source, enum DrawLevelOvr1PGridSlotMode slotMode)
{
#ifdef CTR_NATIVE
\tstruct LevVertex *const *compiled = DrawLevelOvr1P_GetCompiledBlockVertices(vertices, block);
#define LEVEL_PREDECODE_ARGS , compiled
#else
#define LEVEL_PREDECODE_ARGS
#endif
\tDrawLevelOvr1P_SetGridSlotMode(projected, slotMode);
\tDrawLevelOvr1P_ProjectRenderedVertexTriple(vertices, block, projected, 0, 1, 2, source LEVEL_PREDECODE_ARGS);
\tDrawLevelOvr1P_ProjectRenderedVertexTriple(vertices, block, projected, 3, 4, 5, source LEVEL_PREDECODE_ARGS);
\tDrawLevelOvr1P_SetActiveDrawOrderLow(block);
\tDrawLevelOvr1P_ProjectRenderedVertexTriple(vertices, block, projected, 6, 7, 8, source LEVEL_PREDECODE_ARGS);
#undef LEVEL_PREDECODE_ARGS
}"""
s=swap(s,render_grid,render_grid_repl,"rendered grid")
# ensure generated source contains exact clean C escape for log
assert 'positions remain live\\n' in s
g=normalized(gte)
old="""\tfor (int v = 0; v < 3; v++)
\t{
\t\th_over_sz3 = GTE_RotTransPers(v, 0);
\t}"""
new="""\t/* Fixed 3-vertex command: allow the x86 optimizer to specialize each
\t * vertex load and remove loop/index tests. GTE FIFO and flags still update
\t * in the original 0 -> 1 -> 2 order. */
\tGTE_RotTransPers(0, 0);
\tGTE_RotTransPers(1, 0);
\th_over_sz3 = GTE_RotTransPers(2, 0);"""
g=swap(g,old,new,"GTE RTPT loop")
# Validate internal invariants and keep original CRLF.
assert s.count("DrawLevelOvr1P_CompileLevelVertices(mesh)") == 1
assert s.count("DrawLevelOvr1P_GetCompiledBlockVertices(vertices, block)") == 2
assert s.count("#define LEVEL_PREDECODE_ARGS") == 4
assert s.count("#undef LEVEL_PREDECODE_ARGS") == 2
for p,data in ((src,s),(gte,g)):
    p.write_bytes(data.replace("\n","\r\n").encode("utf-8"))
    print("MODIFIED",p,"SHA256",hashlib.sha256(p.read_bytes()).hexdigest())
print("RESULT SOURCE_PATCH_OK; no exe installed; no stress test run")
