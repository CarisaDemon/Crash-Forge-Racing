"""Safe opt-in 4x1 selector cache on PS1 classic draw path.
Build per-block selector index table at level load; skip repeat shifts in hot path.
Requires debug/level_selector_cache_qa.enable for runtime fast path.
No exe install and no game process interaction.
"""
from pathlib import Path
import hashlib
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
path=root/"game"/"226"/"226_00_DrawLevelOvr1P.c"
raw=path.read_bytes()
eol="\r\n" if b"\r\n" in raw else "\n"
old=raw.decode("utf-8").replace("\r\n","\n")
new=old
def replace(source, substitute, label):
 global new
 matches=new.count(source)
 if matches !=1:raise RuntimeError(f"{label}: expected exactly one match; got {matches}")
 new=new.replace(source,substitute,1)

replace(
'''static u32 DrawLevelOvr1P_Select4x1ProjectedIndices(const struct QuadBlock *block, const struct DrawLevelOvr1PFaceSelector *selector, int *indices)
{
''',
'''#if defined(CTR_NATIVE)
static int DrawLevelOvr1P_TryCached4x1Selector(
    const struct QuadBlock *block,
    const struct DrawLevelOvr1PFaceSelector *selector,
    u32 tableWord, int *indices);
#endif

static u32 DrawLevelOvr1P_Select4x1ProjectedIndices(const struct QuadBlock *block, const struct DrawLevelOvr1PFaceSelector *selector, int *indices)
{
''', "forward decl cache")

replace(
'''\tDrawLevelOvr1P_Scratch()->selected4x1TableWord = tableWord;

\tfor (s32 vertexIndex = 0; vertexIndex < 4; vertexIndex++)
''',
'''\tDrawLevelOvr1P_Scratch()->selected4x1TableWord = tableWord;

#if defined(CTR_NATIVE)
    /* Selected tableWord and slot still come from LIVE retail scratch data;
     * caching only the immutable selector decode preserves OT/UV semantics. */
    if (DrawLevelOvr1P_TryCached4x1Selector(block,selector,tableWord,indices))
        return tableWord;
#endif
\tfor (s32 vertexIndex = 0; vertexIndex < 4; vertexIndex++)
''', "conditional selector fastpath")

replace(
'''struct DrawLevelOvr1PCompiledVertices
{
    struct LevVertex *v[9];
    /* One-time retail selector decode for each 4x1 face. Live vertex
''',
'''struct DrawLevelOvr1PCompiledVertices
{
    struct LevVertex *v[9];
    /* Native classic 4x1 selector decode, loaded once per mesh.
     * The exact table word and active draw_order_low are both checked at
     * runtime to avoid stale data if custom maps mutate the overlay data. */
    u32 nativeSelectorWord[4];
    u8 nativeSelectorCorner[4][4];
    u8 nativeSelectorMask;
    /* One-time retail selector decode for each 4x1 face. Live vertex
''', "compiled record selector fields")

replace(
'''static s32 sDrawLevelOvr1P_CompiledQuadCount;

static void DrawLevelOvr1P_ResetCompiledVertices(void)
''',
'''static s32 sDrawLevelOvr1P_CompiledQuadCount;

/* Never enabled in a stable build unless the user deliberately creates the
 * QA marker. No change to gameplay, render output, or OT packet structure. */
static int DrawLevelOvr1P_TryCached4x1Selector(
    const struct QuadBlock *block,
    const struct DrawLevelOvr1PFaceSelector *selector,
    u32 tableWord, int *indices)
{
    static int checked,enabled,logged;
    static unsigned long hits;
    if(!checked)
    {
        FILE *f=fopen("debug/level_selector_cache_qa.enable","rb");
        enabled=(f!=NULL);
        if(f)fclose(f);
        checked=1;
    }
    if(!enabled || block==NULL || selector==NULL || indices==NULL)
        return 0;
    if (!logged)
    {
        Platform_Log("[LEVEL CPU] opt-in classic 4x1 selector cache active (exact retail table-word check)\\n");
        logged=1;
    }
    const uintptr_t addr=(uintptr_t)block;
    const uintptr_t start=(uintptr_t)sDrawLevelOvr1P_CompiledQuadBase;
    if (start==0 || addr<start ||
        sDrawLevelOvr1P_CompiledVertices==NULL ||
        sDrawLevelOvr1P_CompiledQuadCount<=0 ||
        DrawLevelOvr1P_GetActiveDrawOrderLow()!=block->draw_order_low)
        return 0;
    const uintptr_t diff=addr-start;
    if ((diff%sizeof(*block))!=0 ||
        diff/sizeof(*block)>=(size_t)sDrawLevelOvr1P_CompiledQuadCount)
        return 0;
    const struct DrawLevelOvr1PCompiledVertices *entry=
        &sDrawLevelOvr1P_CompiledVertices[diff/sizeof(*block)];
    int face=-1;
    for(int f=0;f<4;++f)
    {
        if(selector==&sDrawLevelOvr1P4x1FaceSelectors[f])
        {
            face=f;
            break;
        }
    }
    if(face<0 || !(entry->nativeSelectorMask & (1u<<face)) ||
       entry->nativeSelectorWord[face]!=tableWord)
        return 0;

    for(int c=0;c<4;++c)
        indices[c]=entry->nativeSelectorCorner[face][c];
    ++hits;
    if((hits&65535ul)==0)
        Platform_Log("[LEVEL CPU] classic 4x1 selector cache hits=%lu\\n",hits);
    return 1;
}

static void DrawLevelOvr1P_ResetCompiledVertices(void)
''',"native classic cached selector lookup")

replace(
'''        out[i].valid = (u8)valid;
    }
    /* Stage 1: precompile the world-space 3x3 topology of each quadblock into
''',
'''        out[i].valid = (u8)valid;
        if (!valid) continue;
        /* Predecode retail 4x1 face table once. A custom table that does not
         * map every corner to one of our 9 live projected vertices simply
         * leaves that face on the unchanged retail selector path. */
        for(int face=0;face<4;++face)
        {
            const struct DrawLevelOvr1PFaceSelector *sel=
                &sDrawLevelOvr1P4x1FaceSelectors[face];
            const u32 pattern=(block->draw_order_low >> sel->drawOrderShift)&0x1fu;
            if(pattern>=OVR226_SCRATCH_INIT_WORD_COUNT)continue;
            const u32 word=R226.scratchInitTable[pattern];
            u8 corners[4];
            int legal=1;
            for(int c=0;c<4;++c)
            {
                const u32 shift=(word>>((3-c)*8))&0x1fu;
                const u32 offset=(sel->selector>>shift)&0xffu;
                if(offset % sizeof(struct DrawLevelOvr1PScratchVertex)!=0 ||
                   offset/sizeof(struct DrawLevelOvr1PScratchVertex)>=9u)
                {
                    legal=0;
                    break;
                }
                corners[c]=(u8)(offset/sizeof(struct DrawLevelOvr1PScratchVertex));
            }
            if(!legal)continue;
            out[i].nativeSelectorWord[face]=word;
            for(int c=0;c<4;++c)
                out[i].nativeSelectorCorner[face][c]=corners[c];
            out[i].nativeSelectorMask|=(u8)(1u<<face);
        }
    }
    /* Stage 1: precompile the world-space 3x3 topology of each quadblock into
''', "once-per-level selector construction")

if path.read_bytes()!=raw:raise RuntimeError("Source changed concurrently; no write performed")
backup=root/"backups"/"classic_selector_cpu_cache_20261010"
backup.mkdir(parents=True,exist_ok=True)
dest=backup/(path.name+".before_"+hashlib.sha256(raw).hexdigest()[:12]+".bak")
if not dest.exists():dest.write_bytes(raw)
path.write_bytes(new.replace("\n",eol).encode("utf-8"))
print("BACKUP",dest)
print("PATCHED",path,"delta_bytes",len(new)-len(old))
print("OPT-IN ONLY: debug/level_selector_cache_qa.enable")
print("NO_BUILD_NO_INSTALL_NO_GAME_PROCESS")
