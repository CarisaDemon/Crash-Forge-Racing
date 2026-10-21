from pathlib import Path
p=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\game\230\MM_Mods.c")
s=p.read_text(encoding="utf-8")
def insert(anchor,code):
 global s
 count=s.count(anchor)
 if count!=1: raise RuntimeError("Expected 1 anchor, got %d: %s"%(count,anchor[:120]))
 s=s.replace(anchor,code+"\n"+anchor,1)

insert("static void MM_Mods_DrawPending(",r"""/* Track and music packs share the same compact, paginated detail pane.
 * Music toggles affect package availability only. Playback choice per level
 * will be configured later in Options > Audio > Music. */
static int MM_Mods_ManagedCount(int kind)
{
    int count = 0;
    if (kind == NATIVE_MODS_TRACK_CATEGORY) return s_nativeTrackPackCount;
    for (int i = 0; i < s_nativeMusicPackCount; ++i)
        if (s_nativeMusicPacks[i].kind == kind) ++count;
    return count;
}

static struct NativeManagedPack *MM_Mods_ManagedAt(int kind, int index)
{
    if (index < 0) return NULL;
    if (kind == NATIVE_MODS_TRACK_CATEGORY)
        return index < s_nativeTrackPackCount ?
            &s_nativeTrackPacks[index] : NULL;

    for (int i = 0; i < s_nativeMusicPackCount; ++i)
    {
        if (s_nativeMusicPacks[i].kind == kind)
        {
            if (index == 0) return &s_nativeMusicPacks[i];
            --index;
        }
    }
    return NULL;
}

static int *MM_Mods_ManagedPage(int kind)
{
    if (kind == NATIVE_MODS_TRACK_CATEGORY) return &s_nativeTrackPage;
    if (kind == NATIVE_MODS_MUSIC_CSEQ) return &s_nativeCseqPage;
    return &s_nativeOggPage;
}

static int *MM_Mods_ManagedRow(int kind)
{
    if (kind == NATIVE_MODS_TRACK_CATEGORY) return &s_nativeTrackRow;
    if (kind == NATIVE_MODS_MUSIC_CSEQ) return &s_nativeCseqRow;
    return &s_nativeOggRow;
}

static int MM_Mods_TrackRecognized(const struct NativeManagedPack *pack)
{
    if (!pack || !pack->formatOK || !pack->enabled)
        return 0;
    for (int i = 0; i < NativeCustomTracks_Count(); ++i)
        if (MM_Mods_EqualsIgnoreCase(
            NativeCustomTracks_Name(i), pack->displayName))
            return 1;
    return 0;
}

static void MM_Mods_ToggleManagedPack(int kind, int absoluteIndex)
{
    struct NativeManagedPack *pack =
        MM_Mods_ManagedAt(kind, absoluteIndex);
    char slug[64];
    int enabled;

    if (!pack) return;
    if (kind != NATIVE_MODS_TRACK_CATEGORY && !pack->formatOK)
    {
        /* A missing audio file cannot be enabled as a usable pack. */
        OtherFX_Play(5, 1);
        return;
    }

    enabled = !pack->enabled;
    snprintf(slug, sizeof(slug), "%s", pack->slug);
    if (!MM_Mods_WriteEnabled(pack->iniPath,
                             kind == NATIVE_MODS_TRACK_CATEGORY ?
                             "track" : "music", enabled))
    {
        OtherFX_Play(2, 1);
        return;
    }

    MM_Mods_ScanManagedPacks();
    Platform_Log("[MODS] %s pack %s: %s\n",
        kind == NATIVE_MODS_TRACK_CATEGORY ? "track" :
        kind == NATIVE_MODS_MUSIC_OGG ? "ogg" : "cseq",
        slug, enabled ? "enabled" : "disabled");
    Platform_LogFlush();
    OtherFX_Play(1, 1);
}

static void MM_Mods_DrawManagedPacks(int offsetX, int interactive, int kind)
{
    int count = MM_Mods_ManagedCount(kind);
    int *page = MM_Mods_ManagedPage(kind);
    int *row = MM_Mods_ManagedRow(kind);
    int pages = (count + NATIVE_MODS_TRACK_ROWS - 1) /
                NATIVE_MODS_TRACK_ROWS;
    int start, visible, mouseX = -1, mouseY = -1;
    int y = NATIVE_MODS_LIST_Y;
    const char *title =
        kind == NATIVE_MODS_TRACK_CATEGORY ? "TRACKS" :
        kind == NATIVE_MODS_MUSIC_OGG ? "OGG PACKS" : "CSEQ PACKS";
    char footer[96];

    if (pages < 1) pages = 1;
    if (*page >= pages) *page = pages - 1;
    if (*page < 0) *page = 0;

    start = (*page) * NATIVE_MODS_TRACK_ROWS;
    visible = count - start;
    if (visible > NATIVE_MODS_TRACK_ROWS)
        visible = NATIVE_MODS_TRACK_ROWS;
    if (visible < 0) visible = 0;
    if (*row >= visible) *row = visible > 0 ? visible - 1 : 0;
    if (*row < 0) *row = 0;

    MM_Mods_DrawPanelTitle(offsetX, title);
    RECTMENU_NativeTouchGet(&mouseX, &mouseY);

    if (visible == 0)
    {
        const char *message =
            kind == NATIVE_MODS_TRACK_CATEGORY ? "NO TRACK MODS FOUND" :
            kind == NATIVE_MODS_MUSIC_OGG ? "NO OGG PACKS FOUND" :
            "NO CSEQ PACKS FOUND";
        MM_Mods_DrawCenteredFit(message,
            NATIVE_MODS_PANEL_CENTER_X + offsetX, 95,
            FONT_SMALL, WHITE, NATIVE_MODS_CONTENT_W - 12);
        MM_Mods_DrawCenteredFit(
            kind == NATIVE_MODS_TRACK_CATEGORY ?
                "ADD TRACK.INI TO MODS" : "ADD MUSIC.INI TO MODS",
            NATIVE_MODS_PANEL_CENTER_X + offsetX,
            NATIVE_MODS_FOOTER_Y, FONT_SMALL, ORANGE,
            NATIVE_MODS_CONTENT_W - 8);
        MM_Mods_DrawPanelBackground(offsetX);
        return;
    }

    for (int i = 0; i < visible; ++i)
    {
        int absolute = start + i;
        struct NativeManagedPack *pack =
            MM_Mods_ManagedAt(kind, absolute);
        int hovered = 0, clicked = 0;
        const char *status;
        int stride;
        if (!pack) continue;

        if (!pack->enabled) status = "[OFF]";
        else if (!pack->formatOK) status = "[CHECK]";
        else if (kind == NATIVE_MODS_TRACK_CATEGORY)
            status = MM_Mods_TrackRecognized(pack) ?
                     "[READY]" : "[CHECK]";
        else status = "[ON]";

        stride = MM_Mods_DrawWrappedRow(
            offsetX, y, pack->displayName, status,
            (*row) == i, interactive, mouseX, mouseY,
            &hovered, &clicked);
        if (hovered) *row = i;
        if (clicked)
        {
            *row = i;
            MM_Mods_ToggleManagedPack(kind, absolute);
            RECTMENU_ClearInput();
            MM_Mods_DrawPanelBackground(offsetX);
            return;
        }
        y += stride;
    }

    {
        struct NativeManagedPack *selected =
            MM_Mods_ManagedAt(kind, start + *row);
        if (kind == NATIVE_MODS_TRACK_CATEGORY)
            snprintf(footer, sizeof(footer),
                     "TOGGLE   PAGE %d/%d", *page + 1, pages);
        else
            snprintf(footer, sizeof(footer), "%d SONGS  PAGE %d/%d",
                     selected ? selected->songCount : 0,
                     *page + 1, pages);
    }
    MM_Mods_DrawCenteredFit(footer,
        NATIVE_MODS_PANEL_CENTER_X + offsetX,
        NATIVE_MODS_FOOTER_Y, FONT_SMALL, ORANGE,
        NATIVE_MODS_CONTENT_W - 8);
    MM_Mods_DrawPanelBackground(offsetX);
}

static void MM_Mods_DrawTracks(int offsetX, int interactive)
{
    MM_Mods_DrawManagedPacks(offsetX, interactive,
                             NATIVE_MODS_TRACK_CATEGORY);
}

static void MM_Mods_DrawMusicPacks(int offsetX, int interactive, int kind)
{
    MM_Mods_DrawManagedPacks(offsetX, interactive, kind);
}
""")
insert("static void MM_Mods_HandleOpenInput(void)",r"""static void MM_Mods_HandleManagedInput(u32 tap, int kind)
{
    int count = MM_Mods_ManagedCount(kind);
    int *page = MM_Mods_ManagedPage(kind);
    int *row = MM_Mods_ManagedRow(kind);
    int pages = (count + NATIVE_MODS_TRACK_ROWS - 1) /
                NATIVE_MODS_TRACK_ROWS;
    int start, visible;

    if (pages < 1) pages = 1;
    if (*page >= pages) *page = pages - 1;
    if (*page < 0) *page = 0;
    start = *page * NATIVE_MODS_TRACK_ROWS;
    visible = count - start;
    if (visible > NATIVE_MODS_TRACK_ROWS) visible = NATIVE_MODS_TRACK_ROWS;
    if (visible < 0) visible = 0;

    if (tap & BTN_UP && visible > 0)
    {
        if (--(*row) < 0) *row = visible - 1;
        OtherFX_Play(0, 1);
    }
    else if (tap & BTN_DOWN && visible > 0)
    {
        if (++(*row) >= visible) *row = 0;
        OtherFX_Play(0, 1);
    }
    if ((tap & BTN_LEFT) && *page > 0)
    {
        --(*page); *row = 0; OtherFX_Play(0, 1);
    }
    else if ((tap & BTN_RIGHT) && *page + 1 < pages)
    {
        ++(*page); *row = 0; OtherFX_Play(0, 1);
    }

    if (tap & (BTN_CIRCLE | BTN_CROSS_one) && visible > 0)
        MM_Mods_ToggleManagedPack(kind,
                                  *page * NATIVE_MODS_TRACK_ROWS + *row);
}

static void MM_Mods_HandleTrackInput(u32 tap)
{
    MM_Mods_HandleManagedInput(tap, NATIVE_MODS_TRACK_CATEGORY);
}

static void MM_Mods_HandleMusicInput(u32 tap, int kind)
{
    MM_Mods_HandleManagedInput(tap, kind);
}
""")
# Initialize page focus/cursors whenever Mods is opened; use existing
# registry with no persistent changes to the player's live loadout.
needle="""    s_nativeKartPage = 0;
    s_nativeModsState = NATIVE_MODS_OPENING;"""
replace="""    s_nativeKartPage = 0;
    s_nativeTrackPage = s_nativeTrackRow = 0;
    s_nativeOggPage = s_nativeOggRow = 0;
    s_nativeCseqPage = s_nativeCseqRow = 0;
    s_nativeModsState = NATIVE_MODS_OPENING;"""
if s.count(needle)!=1: raise RuntimeError("Open initializer missing")
s=s.replace(needle,replace,1)

p.write_text(s,encoding="utf-8")
print("MANAGED_LISTS_AND_INPUT_READY",len(s),"chars")
