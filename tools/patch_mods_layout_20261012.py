from pathlib import Path
p=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\game\230\MM_Mods.c")
s=p.read_text(encoding="utf-8")
def replace(old,new):
 global s
 n=s.count(old)
 if n!=1: raise RuntimeError("Expected one block, saw %d: %r"%(n,old[:90]))
 s=s.replace(old,new,1)
def between(a,b,replacement):
 global s
 start=s.index(a)
 end=s.index(b,start)
 s=s[:start]+replacement+"\n"+s[end:]
replace("""/* Keep the original right edge exactly at x=506. Grow the browser LEFT
 * across the formerly empty screen; none of the host/window coordinates
 * or title-screen launchers are moved. */
#define NATIVE_MODS_PANEL_X 6
#define NATIVE_MODS_PANEL_Y 6
#define NATIVE_MODS_PANEL_W 500
#define NATIVE_MODS_PANEL_H 204
#define NATIVE_MODS_PANEL_CENTER_X (NATIVE_MODS_PANEL_X + NATIVE_MODS_PANEL_W / 2)
#define NATIVE_MODS_CONTENT_X (NATIVE_MODS_PANEL_X + 10)
#define NATIVE_MODS_CONTENT_W (NATIVE_MODS_PANEL_W - 20)
#define NATIVE_MODS_TITLE_Y 17
#define NATIVE_MODS_LIST_Y 37
#define NATIVE_MODS_FOOTER_Y 190
#define NATIVE_MODS_ROW_LINE_H 10
#define NATIVE_MODS_ROW_GAP 1""","""/* Dual-pane Mods browser. Keep the original category box at x=270,
 * exactly as it was before the full-width experiment. The new details
 * panel takes ONLY the previously unused space on its left. */
#define NATIVE_MODS_NAV_X 270
#define NATIVE_MODS_NAV_Y 6
#define NATIVE_MODS_NAV_W 236
#define NATIVE_MODS_NAV_H 204
#define NATIVE_MODS_NAV_CENTER_X (NATIVE_MODS_NAV_X + NATIVE_MODS_NAV_W / 2)
#define NATIVE_MODS_NAV_CONTENT_X (NATIVE_MODS_NAV_X + 8)
#define NATIVE_MODS_NAV_CONTENT_W (NATIVE_MODS_NAV_W - 16)
#define NATIVE_MODS_NAV_LIST_Y 40

#define NATIVE_MODS_PANEL_X 6
#define NATIVE_MODS_PANEL_Y 6
#define NATIVE_MODS_PANEL_W 258
#define NATIVE_MODS_PANEL_H 204
#define NATIVE_MODS_PANEL_CENTER_X (NATIVE_MODS_PANEL_X + NATIVE_MODS_PANEL_W / 2)
#define NATIVE_MODS_CONTENT_X (NATIVE_MODS_PANEL_X + 9)
#define NATIVE_MODS_CONTENT_W (NATIVE_MODS_PANEL_W - 18)
/* Title is beneath the native BACK chrome in the top-left corner. */
#define NATIVE_MODS_TITLE_Y 36
#define NATIVE_MODS_LIST_Y 54
#define NATIVE_MODS_FOOTER_Y 190
#define NATIVE_MODS_ROW_LINE_H 10
#define NATIVE_MODS_ROW_GAP 1""")
replace("""#define NATIVE_MODS_CHARACTER_ROWS 6
#define NATIVE_MODS_INSTALLED_ROWS 6
#define NATIVE_MODS_WHEEL_ROWS 6
#define NATIVE_MODS_KART_ROWS 6""","""#define NATIVE_MODS_CHARACTER_ROWS 5
#define NATIVE_MODS_INSTALLED_ROWS 5
#define NATIVE_MODS_WHEEL_ROWS 5
#define NATIVE_MODS_KART_ROWS 5
#define NATIVE_MODS_TRACK_ROWS 5
#define NATIVE_MODS_MUSIC_ROWS 5
#define NATIVE_MODS_MAX_TRACKS 64
#define NATIVE_MODS_MAX_MUSIC 64""")
replace("""    NATIVE_MODS_VIEW_TRACKS,
    NATIVE_MODS_VIEW_GENERAL,
};""","""    NATIVE_MODS_VIEW_TRACKS,
    NATIVE_MODS_VIEW_GENERAL,
    NATIVE_MODS_VIEW_OGG_MUSIC,
    NATIVE_MODS_VIEW_CSEQ_MUSIC,
};""")
replace("""static const char *s_nativeModsRootNames[] = {
    "INSTALLED MODS",
    "CHARACTERS",
    "KARTS",
    "WHEELS",
    "TRACKS",
    "GENERAL"
};""","""static const char *s_nativeModsRootNames[] = {
    "CHARACTERS",
    "KARTS",
    "WHEELS",
    "TRACKS",
    "OGG MUSIC",
    "CSEQ MUSIC",
    "GENERAL"
};
/* Do not rely on adjacent enum values: Installed Mods is deliberately
 * removed from the public navigation, not from the racer registry. */
static const int s_nativeModsRootViews[] = {
    NATIVE_MODS_VIEW_CHARACTERS,
    NATIVE_MODS_VIEW_KARTS,
    NATIVE_MODS_VIEW_WHEELS,
    NATIVE_MODS_VIEW_TRACKS,
    NATIVE_MODS_VIEW_OGG_MUSIC,
    NATIVE_MODS_VIEW_CSEQ_MUSIC,
    NATIVE_MODS_VIEW_GENERAL
};""")
replace("""static int s_nativeModsState;
static int s_nativeModsView;""","""static int s_nativeModsState;
static int s_nativeModsView;
static int s_nativeModsContentFocus;""")
between("static void MM_Mods_DrawRoot(int offsetX, int interactive)","static char *MM_Mods_Trim(", r"""static void MM_Mods_DrawNavBackground(int offsetX)
{
    RECT nav = {
        (s16)(NATIVE_MODS_NAV_X + offsetX),
        NATIVE_MODS_NAV_Y, NATIVE_MODS_NAV_W, NATIVE_MODS_NAV_H
    };
    RECTMENU_DrawInnerRect(&nav, 4, sdata->gGT->backBuffer->otMem.uiOT);
}

/* The original category list never moves from x=270..506.
 * Pointing at it previews the related panel; clicking takes keyboard focus
 * into the details area. An unmoving cursor cannot steal controller focus. */
static void MM_Mods_DrawRoot(int offsetX, int interactive)
{
    struct GameTracker *gGT = sdata->gGT;
    u32 *ot = gGT->backBuffer->otMem.uiOT;
    int mouseX = -1, mouseY = -1;
    int y = NATIVE_MODS_NAV_LIST_Y;
    RECTMENU_NativeTouchGet(&mouseX, &mouseY);

    MM_Mods_DrawCenteredFit("MODS",
        NATIVE_MODS_NAV_CENTER_X + offsetX, 15,
        FONT_SMALL, ORANGE, NATIVE_MODS_NAV_CONTENT_W - 8);

    for (int i = 0; i < NATIVE_MODS_ROOT_COUNT; i++)
    {
        RECT rowRect = {
            (s16)(NATIVE_MODS_NAV_CONTENT_X + offsetX),
            (s16)(y - 2), NATIVE_MODS_NAV_CONTENT_W, 16
        };
        const int inside = interactive &&
            MM_Mods_PointInRect(mouseX, mouseY, &rowRect);
        const int clicked = inside &&
            RECTMENU_NativeTouchConsumeRect(&rowRect);

        if ((inside && s_nativeModsMouseMoved) || clicked)
        {
            s_nativeModsRow = i;
            s_nativeModsView = s_nativeModsRootViews[i];
            s_nativeModsContentFocus = clicked ? 1 : 0;
        }

        MM_Mods_DrawCenteredFit(s_nativeModsRootNames[i],
            NATIVE_MODS_NAV_CENTER_X + offsetX, y,
            FONT_SMALL, WHITE, NATIVE_MODS_NAV_CONTENT_W - 12);
        if (s_nativeModsRow == i)
            CTR_Box_DrawClearBox(&rowRect, &sdata->menuRowHighlight_Normal,
                                 TRANS_50_DECAL, ot);
        y += 19;
    }

    MM_Mods_DrawCenteredFit(
        s_nativeModsContentFocus ? "BACK: CATEGORIES" : "SELECT A CATEGORY",
        NATIVE_MODS_NAV_CENTER_X + offsetX, NATIVE_MODS_FOOTER_Y,
        FONT_SMALL, ORANGE, NATIVE_MODS_NAV_CONTENT_W - 8);
    MM_Mods_DrawNavBackground(offsetX);
}
""")
# The background for the detail pane stays in the original per-category
# draw functions. Root is always rendered beside it by DrawView.
between("static void MM_Mods_DrawView(int view, int offsetX, int interactive)","static void MM_Mods_Open(",r"""static void MM_Mods_DrawView(int view, int offsetX, int interactive)
{
    int activeView = view == NATIVE_MODS_VIEW_ROOT ?
        s_nativeModsRootViews[s_nativeModsRow] : view;

    switch (activeView)
    {
        case NATIVE_MODS_VIEW_INSTALLED:
        case NATIVE_MODS_VIEW_CHARACTERS:
            MM_Mods_DrawCharacters(offsetX, interactive);
            break;
        case NATIVE_MODS_VIEW_KARTS:
            MM_Mods_DrawKarts(offsetX, interactive);
            break;
        case NATIVE_MODS_VIEW_WHEELS:
            MM_Mods_DrawWheels(offsetX, interactive);
            break;
        case NATIVE_MODS_VIEW_TRACKS:
            MM_Mods_DrawTracks(offsetX, interactive);
            break;
        case NATIVE_MODS_VIEW_OGG_MUSIC:
            MM_Mods_DrawMusicPacks(offsetX, interactive, NATIVE_MODS_MUSIC_OGG);
            break;
        case NATIVE_MODS_VIEW_CSEQ_MUSIC:
            MM_Mods_DrawMusicPacks(offsetX, interactive, NATIVE_MODS_MUSIC_CSEQ);
            break;
        case NATIVE_MODS_VIEW_GENERAL:
            MM_Mods_DrawGeneral(offsetX, interactive);
            break;
        default:
            MM_Mods_DrawCharacters(offsetX, interactive);
            break;
    }

    /* The category list stays on-screen in exactly the old location. */
    MM_Mods_DrawRoot(offsetX, interactive);
}
""")
replace("""    s_nativeModsView = NATIVE_MODS_VIEW_ROOT;
    s_nativeModsNextView = NATIVE_MODS_VIEW_ROOT;""","""    s_nativeModsView = NATIVE_MODS_VIEW_CHARACTERS;
    s_nativeModsNextView = NATIVE_MODS_VIEW_CHARACTERS;
    s_nativeModsContentFocus = 0;""")
between("static void MM_Mods_GoBack(void)","static void MM_Mods_HandleInstalledInput(",r"""static void MM_Mods_GoBack(void)
{
    if (!s_nativeModsContentFocus)
    {
        s_nativeModsState = NATIVE_MODS_CLOSING;
        MM_Mods_BeginTransition(1);
    }
    else
    {
        /* Go back to category navigation, keeping the selected page visible. */
        s_nativeModsContentFocus = 0;
        s_nativeModsView = s_nativeModsRootViews[s_nativeModsRow];
    }
    RECTMENU_ClearInput();
}

static void MM_Mods_ActivateRootRow(void)
{
    s_nativeModsView = s_nativeModsRootViews[s_nativeModsRow];
    s_nativeModsContentFocus = 1;
    RECTMENU_ClearInput();
}
""")
between("static void MM_Mods_HandleOpenInput(void)","int MM_Mods_UpdateMainMenu(",r"""static void MM_Mods_HandleOpenInput(void)
{
    u32 tap = sdata->AnyPlayerTap;

    if (tap & (BTN_TRIANGLE | BTN_SQUARE_one))
    {
        MM_Mods_GoBack();
        return;
    }

    if (!s_nativeModsContentFocus)
    {
        if (tap & BTN_UP)
        {
            if (--s_nativeModsRow < 0)
                s_nativeModsRow = NATIVE_MODS_ROOT_COUNT - 1;
            OtherFX_Play(0, 1);
        }
        else if (tap & BTN_DOWN)
        {
            if (++s_nativeModsRow >= NATIVE_MODS_ROOT_COUNT)
                s_nativeModsRow = 0;
            OtherFX_Play(0, 1);
        }

        s_nativeModsView = s_nativeModsRootViews[s_nativeModsRow];
        if (tap & (BTN_CIRCLE | BTN_CROSS_one | BTN_LEFT))
        {
            OtherFX_Play(1, 1);
            MM_Mods_ActivateRootRow();
        }
        return;
    }

    switch (s_nativeModsView)
    {
        case NATIVE_MODS_VIEW_CHARACTERS:
            MM_Mods_HandleCharactersInput(tap); break;
        case NATIVE_MODS_VIEW_KARTS:
            MM_Mods_HandleKartsInput(tap); break;
        case NATIVE_MODS_VIEW_WHEELS:
            MM_Mods_HandleWheelsInput(tap); break;
        case NATIVE_MODS_VIEW_TRACKS:
            MM_Mods_HandleTrackInput(tap); break;
        case NATIVE_MODS_VIEW_OGG_MUSIC:
            MM_Mods_HandleMusicInput(tap, NATIVE_MODS_MUSIC_OGG); break;
        case NATIVE_MODS_VIEW_CSEQ_MUSIC:
            MM_Mods_HandleMusicInput(tap, NATIVE_MODS_MUSIC_CSEQ); break;
        case NATIVE_MODS_VIEW_GENERAL:
            if (tap & (BTN_CIRCLE | BTN_CROSS_one))
            {
                MM_Mods_RefreshCharacters();
                OtherFX_Play(1, 1);
            }
            break;
        default: break;
    }
}
""")
replace("""    if (interactive && s_nativeModsMouseMoved &&
        MM_Mods_PointInRect(mouseX, mouseY, &refreshRect))
        s_nativeModsRow = 0;""","""    /* Hover never changes the selected category. General has one action. */
    (void)mouseX;
    (void)mouseY;""")
replace("""    if (s_nativeModsRow == 0)
        CTR_Box_DrawClearBox(&refreshRect, &sdata->menuRowHighlight_Normal,
                             TRANS_50_DECAL, ot);""","""    if (s_nativeModsContentFocus)
        CTR_Box_DrawClearBox(&refreshRect, &sdata->menuRowHighlight_Normal,
                             TRANS_50_DECAL, ot);""")
replace('MM_Mods_DrawCenteredFit("RELOADS CHARACTER / KART / WHEEL INI",','MM_Mods_DrawCenteredFit("RELOADS ALL MOD PACKS",')
replace('MM_Mods_DrawCenteredFit("OFFSETS APPLY WITHOUT RESTART",','MM_Mods_DrawCenteredFit("UPDATES TRACK AND MUSIC LISTS",')
# A click in the details pane puts the keyboard focus there.
replace("""        *clicked = inside && RECTMENU_NativeTouchConsumeRect(&rowRect);
    }

    DecalFont_DrawLine(line1,""","""        *clicked = inside && RECTMENU_NativeTouchConsumeRect(&rowRect);
        if (*clicked)
            s_nativeModsContentFocus = 1;
    }

    DecalFont_DrawLine(line1,""")
p.write_text(s, encoding="utf-8")
print("LAYOUT_PATCH_OK",len(s),"chars")
