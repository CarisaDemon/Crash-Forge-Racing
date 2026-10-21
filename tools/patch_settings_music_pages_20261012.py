from pathlib import Path
p=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\game\MAIN\MainFreeze.c")
s=p.read_text(encoding="utf-8")
def one(old,new):
 global s
 n=s.count(old)
 if n!=1: raise RuntimeError("Replace expected 1, got %s: %r"%(n,old[:90]))
 s=s.replace(old,new,1)
one('#include "platform/native_input_glyphs.h"','#include "platform/native_input_glyphs.h"\n#include "platform/native_music_selection.h"')
one('''\tNATIVE_OPTIONS_PAGE_ADVANCED_GRAPHICS = 5,
};''','''\tNATIVE_OPTIONS_PAGE_ADVANCED_GRAPHICS = 5,
\tNATIVE_OPTIONS_PAGE_MUSIC = 6,
\tNATIVE_OPTIONS_PAGE_MUSIC_LEVELS = 7,
\tNATIVE_OPTIONS_PAGE_MUSIC_SONGS = 8,
};''')
one('''\tNATIVE_OPTIONS_AUDIO_ROW_COUNT = 5,''','''\tNATIVE_OPTIONS_AUDIO_ROW_COUNT = 6,
\tNATIVE_OPTIONS_MUSIC_ROOT_ROWS = 5,
\tNATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE = 6,''')
one('static s16 s_nativeOptionsRows[6];','''static s16 s_nativeOptionsRows[9];
/* Unlike volume sliders, custom music choices persist per level and need
 * pagination when hundreds of community songs are installed. */
static int s_nativeMusicLevelPage;
static int s_nativeMusicSongPage;
static int s_nativeMusicSelectedLevel;''')
one('''\tmemset(s_nativeOptionsRows, 0, sizeof(s_nativeOptionsRows));

\ts_nativeControlsView''','''\tmemset(s_nativeOptionsRows, 0, sizeof(s_nativeOptionsRows));
\ts_nativeMusicLevelPage=0;
\ts_nativeMusicSongPage=0;
\ts_nativeMusicSelectedLevel=0;

\ts_nativeControlsView''')
one('''\tDecalFont_DrawLine("BACK", 78 + offsetX, 134, FONT_SMALL, ORANGE);
\tMainFreeze_NativeOptionsDrawActionBinding(
\t\t0, PLATFORM_INPUT_ACTION_TRIANGLE, offsetX, 134);

\tMainFreeze_NativeOptionsDrawCursor(offsetX, 59 + (row * 18), 14);
\tMainFreeze_NativeOptionsDrawFrame("AUDIO", offsetX, 145);''','''\tDecalFont_DrawLine("MUSIC", 78 + offsetX, 134, FONT_SMALL, ORANGE);
\tDecalFont_DrawLine("CHOOSE SONGS >", 434 + offsetX, 134,
\t                   FONT_SMALL, JUSTIFY_RIGHT | WHITE);
\tDecalFont_DrawLine("BACK", 78 + offsetX, 152, FONT_SMALL, ORANGE);
\tMainFreeze_NativeOptionsDrawActionBinding(
\t\t0, PLATFORM_INPUT_ACTION_TRIANGLE, offsetX, 152);

\tMainFreeze_NativeOptionsDrawCursor(offsetX, 59 + (row * 18), 14);
\tMainFreeze_NativeOptionsDrawFrame("AUDIO", offsetX, 173);''')
# Insert pages before page dispatcher
anchor='static void MainFreeze_NativeOptionsDrawPage(int page, int offsetX, const GAMEPAD_MainFreeze_MenuPtrOptions *gamepad)'
assert s.count(anchor)==1
insert=r"""/* Music UI reuses the main Options renderer and per-player input.
 * Source EXISTING preserves existing imported CSEQ/legacy OGG by default;
 * ORIGINAL bypasses both; the two PACK modes resolve indexed community
 * songs in the existing CSEQ / OGG playback backends. */
static int MainFreeze_MusicMin(int a,int b) { return a<b?a:b; }

static void MainFreeze_MusicDrawFit(const char *raw,int x,int y,
                                    int width,u32 flags)
{
    char buf[180];
    size_t length;
    if(!raw) raw="";
    snprintf(buf,sizeof(buf),"%s",raw);
    length=strlen(buf);
    while(length>0 &&
          DecalFont_GetLineWidth(buf,FONT_SMALL)>width)
        buf[--length]=0;
    DecalFont_DrawLine(buf,x,y,FONT_SMALL,flags);
}

static int MainFreeze_MusicPackKind(void)
{
    int source=NativeMusicSelection_GetDefaultSource();
    return source==NATIVE_MUSIC_SOURCE_CSEQ ?
           NATIVE_MUSIC_SOURCE_CSEQ : NATIVE_MUSIC_SOURCE_OGG;
}

static const char *MainFreeze_MusicPackLabel(void)
{
    int kind=MainFreeze_MusicPackKind();
    int count=NativeMusicSelection_GetPackCount(kind);
    if(count<=0) return "NONE INSTALLED";
    return NativeMusicSelection_GetPackName(
        kind,NativeMusicSelection_GetDefaultPackIndex(kind));
}

static int MainFreeze_MusicLevelCount(void)
{
    /* Include all retail tracks, arenas and four Adventure hubs. */
    return CITADEL_CITY+1;
}

static int MainFreeze_MusicVisibleLevels(void)
{
    int left=MainFreeze_MusicLevelCount() -
        s_nativeMusicLevelPage*NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE;
    return MainFreeze_MusicMin(
        left>0?left:0,NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE);
}
static int MainFreeze_MusicVisibleChoices(void)
{
    int left=NativeMusicSelection_GetLevelChoiceCount() -
        s_nativeMusicSongPage*NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE;
    return MainFreeze_MusicMin(
        left>0?left:0,NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE);
}
static void MainFreeze_NativeOptionsDrawMusic(int offsetX)
{
    static const char *names[]={
        "DEFAULT SOURCE", "DEFAULT PACK", "BY LEVEL", "REFRESH PACKS",
        "BACK"
    };
    char value[96];
    int row=s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC];
    const int kind=NativeMusicSelection_GetDefaultSource();
    for(int i=0;i<NATIVE_OPTIONS_MUSIC_ROOT_ROWS;i++)
    {
        int y=62+i*23;
        DecalFont_DrawLine(names[i],78+offsetX,y,FONT_SMALL,ORANGE);
        if(i==0)
            MainFreeze_MusicDrawFit(
                NativeMusicSelection_SourceName(kind),
                432+offsetX,y,177,JUSTIFY_RIGHT|WHITE);
        if(i==1)
            MainFreeze_MusicDrawFit(MainFreeze_MusicPackLabel(),
                432+offsetX,y,200,JUSTIFY_RIGHT|WHITE);
        if(i==2)
            DecalFont_DrawLine("CHOOSE >",432+offsetX,y,
                               FONT_SMALL,JUSTIFY_RIGHT|WHITE);
        if(i==3)
            DecalFont_DrawLine("SCAN MODS",432+offsetX,y,
                               FONT_SMALL,JUSTIFY_RIGHT|WHITE);
        if(i==4)
            MainFreeze_NativeOptionsDrawActionBinding(
                0,PLATFORM_INPUT_ACTION_TRIANGLE,offsetX,y);
    }
    MainFreeze_NativeOptionsDrawCursor(
        offsetX,59+row*23,18);
    MainFreeze_NativeOptionsDrawFrame("MUSIC",offsetX,181);
}
static void MainFreeze_NativeOptionsDrawMusicLevels(int offsetX)
{
    const int shown=MainFreeze_MusicVisibleLevels();
    const int row=s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_LEVELS];
    char note[128];
    for(int i=0;i<shown;i++)
    {
        const int level=s_nativeMusicLevelPage*
            NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE+i;
        const char *name=sdata->lngStrings[data.metaDataLEV[level].name_LNG];
        const char *selection=NativeMusicSelection_GetLevelSelectionName(level);
        int y=59+i*21;
        MainFreeze_MusicDrawFit(name,78+offsetX,y,190,ORANGE);
        MainFreeze_MusicDrawFit(selection,430+offsetX,y,181,
                               JUSTIFY_RIGHT|WHITE);
    }
    DecalFont_DrawLine("BACK",78+offsetX,59+shown*21,
                       FONT_SMALL,ORANGE);
    snprintf(note,sizeof(note),"PAGE %d/%d  LEFT/RIGHT",
             s_nativeMusicLevelPage+1,
             (MainFreeze_MusicLevelCount()+
              NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE-1)/
              NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE);
    DecalFont_DrawLine(note,256+offsetX,203,
                       FONT_SMALL,JUSTIFY_CENTER|WHITE);
    MainFreeze_NativeOptionsDrawCursor(
        offsetX,56+row*21,16);
    MainFreeze_NativeOptionsDrawFrame("LEVEL MUSIC",offsetX,197);
}
static void MainFreeze_NativeOptionsDrawMusicSongs(int offsetX)
{
    const int shown=MainFreeze_MusicVisibleChoices();
    const int row=s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_SONGS];
    const char *levelName=sdata->lngStrings[
        data.metaDataLEV[s_nativeMusicSelectedLevel].name_LNG];
    char caption[104];
    for(int i=0;i<shown;i++)
    {
        int choice=s_nativeMusicSongPage*
                   NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE+i;
        int y=59+i*21;
        MainFreeze_MusicDrawFit(
            NativeMusicSelection_GetLevelChoiceName(choice),
            78+offsetX,y,349,
            choice==NativeMusicSelection_GetLevelChoice(
                       s_nativeMusicSelectedLevel) ? ORANGE : WHITE);
    }
    DecalFont_DrawLine("BACK",78+offsetX,59+shown*21,
                       FONT_SMALL,ORANGE);
    snprintf(caption,sizeof(caption),"LEVEL: %.44s",levelName);
    MainFreeze_MusicDrawFit(caption,78+offsetX,35,348,WHITE);
    snprintf(caption,sizeof(caption),"PAGE %d/%d  LEFT/RIGHT",
             s_nativeMusicSongPage+1,
             (NativeMusicSelection_GetLevelChoiceCount()+
              NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE-1)/
              NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE);
    DecalFont_DrawLine(caption,256+offsetX,203,
                       FONT_SMALL,JUSTIFY_CENTER|WHITE);
    MainFreeze_NativeOptionsDrawCursor(
        offsetX,56+row*21,16);
    MainFreeze_NativeOptionsDrawFrame("SELECT SONG",offsetX,197);
}

"""
s=s.replace(anchor,insert+anchor,1)
one('''\tcase NATIVE_OPTIONS_PAGE_AUDIO:
\t\tMainFreeze_NativeOptionsDrawAudio(offsetX);
\t\tbreak;''','''\tcase NATIVE_OPTIONS_PAGE_AUDIO:
\t\tMainFreeze_NativeOptionsDrawAudio(offsetX);
\t\tbreak;
\tcase NATIVE_OPTIONS_PAGE_MUSIC:
\t\tMainFreeze_NativeOptionsDrawMusic(offsetX);
\t\tbreak;
\tcase NATIVE_OPTIONS_PAGE_MUSIC_LEVELS:
\t\tMainFreeze_NativeOptionsDrawMusicLevels(offsetX);
\t\tbreak;
\tcase NATIVE_OPTIONS_PAGE_MUSIC_SONGS:
\t\tMainFreeze_NativeOptionsDrawMusicSongs(offsetX);
\t\tbreak;''')
one('''\tif ((row == 4) && (sdata->AnyPlayerTap & (BTN_CIRCLE | BTN_CROSS_one)))
\t{
\t\tOtherFX_Play(1, 1);
\t\tMainFreeze_NativeOptionsBeginTransition(NATIVE_OPTIONS_PAGE_ROOT, -1);
\t}''','''\tif ((row == 4) && (sdata->AnyPlayerTap & (BTN_CIRCLE | BTN_CROSS_one)))
\t{
\t\tNativeMusicSelection_Reload();
\t\tOtherFX_Play(1, 1);
\t\tMainFreeze_NativeOptionsBeginTransition(NATIVE_OPTIONS_PAGE_MUSIC, 1);
\t}
\tif ((row == 5) && (sdata->AnyPlayerTap & (BTN_CIRCLE | BTN_CROSS_one)))
\t{
\t\tOtherFX_Play(1, 1);
\t\tMainFreeze_NativeOptionsBeginTransition(NATIVE_OPTIONS_PAGE_ROOT, -1);
\t}''')
p.write_text(s,encoding="utf-8")
print("MUSIC_UI_PAGES_APPLIED",len(s))
