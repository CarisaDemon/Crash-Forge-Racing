from pathlib import Path
p=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\game\MAIN\MainFreeze.c")
s=p.read_text(encoding="utf-8")
def rep(old,new):
 global s
 count=s.count(old)
 if count!=1:raise RuntimeError("Expected 1, got %d: %r"%(count,old[:105]))
 s=s.replace(old,new,1)
def seg(start,end,new):
 global s
 a=s.index(start);b=s.index(end,a)
 s=s[:a]+new+"\n"+s[b:]

rep("#include \"platform/native_music_selection.h\"","#include \"platform/native_music_selection.h\"\n#include <platform/native_custom_tracks.h>")
rep("""\tNATIVE_OPTIONS_PAGE_MUSIC_SONGS = 8,
};""","""\tNATIVE_OPTIONS_PAGE_MUSIC_SONGS = 8,
\tNATIVE_OPTIONS_PAGE_MUSIC_TARGETS = 9,
};""")
rep("""\tNATIVE_OPTIONS_MUSIC_ROOT_ROWS = 5,
\tNATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE = 6,""","""\tNATIVE_OPTIONS_MUSIC_ROOT_ROWS = 5,
\tNATIVE_OPTIONS_MUSIC_CATEGORY_ROWS = 8,
\tNATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE = 6,""")
rep("static s16 s_nativeOptionsRows[9];","static s16 s_nativeOptionsRows[10];")
rep("""static int s_nativeMusicSelectedLevel;

static int s_nativeControlsView;""","""static int s_nativeMusicSelectedLevel;
static int s_nativeMusicCategory;

static int s_nativeControlsView;""")
rep("""\ts_nativeMusicSelectedLevel=0;

\ts_nativeControlsView""","""\ts_nativeMusicSelectedLevel=0;
\ts_nativeMusicCategory=0;

\ts_nativeControlsView""")
seg("static int MainFreeze_MusicLevelCount(void)","static void MainFreeze_NativeOptionsDrawPage(",r"""/* Clear, destination-first music navigation. Retail tracks use their
 * real LEV slot. Boss music has its own synthetic cue, independent of
 * the map it is raced on. Custom tracks use ID-based override slots. */
enum
{
    NATIVE_MUSIC_CAT_RACES=0,
    NATIVE_MUSIC_CAT_BATTLES,
    NATIVE_MUSIC_CAT_HUBS,
    NATIVE_MUSIC_CAT_BOSSES,
    NATIVE_MUSIC_CAT_MENU,
    NATIVE_MUSIC_CAT_CUTSCENES,
    NATIVE_MUSIC_CAT_CUSTOM,
    NATIVE_MUSIC_CAT_BACK
};
static const char *s_nativeMusicCategories[]={
    "RACE TRACKS",
    "BATTLE ARENAS",
    "ADVENTURE & HANGOUT",
    "BOSS RACES",
    "MENU & CREDITS",
    "CUTSCENES",
    "CUSTOM TRACKS",
    "BACK"
};
static const int s_nativeMusicMenuSlots[]={MAIN_MENU_LEVEL,CREDITS_CRASH};
static const int s_nativeMusicCutsceneSlots[]={
    INTRO_RACE_TODAY,NAUGHTY_DOG_CRATE,OXIDE_ENDING,OXIDE_TRUE_ENDING
};
static int MainFreeze_MusicTargetCount(void)
{
    switch(s_nativeMusicCategory)
    {
    case NATIVE_MUSIC_CAT_RACES:return 18;
    case NATIVE_MUSIC_CAT_BATTLES:return 7;
    case NATIVE_MUSIC_CAT_HUBS:return 7;
    case NATIVE_MUSIC_CAT_BOSSES:return 1;
    case NATIVE_MUSIC_CAT_MENU:
        return sizeof(s_nativeMusicMenuSlots)/sizeof(s_nativeMusicMenuSlots[0]);
    case NATIVE_MUSIC_CAT_CUTSCENES:
        return sizeof(s_nativeMusicCutsceneSlots)/sizeof(s_nativeMusicCutsceneSlots[0]);
    case NATIVE_MUSIC_CAT_CUSTOM:
        return NativeCustomTracks_Count();
    default:return 0;
    }
}
static int MainFreeze_MusicTargetAt(int pos)
{
    switch(s_nativeMusicCategory)
    {
    case NATIVE_MUSIC_CAT_RACES:return pos;
    case NATIVE_MUSIC_CAT_BATTLES:return NITRO_COURT+pos;
    case NATIVE_MUSIC_CAT_HUBS:
        if(pos<5)return GEM_STONE_VALLEY+pos;
        return pos==5?ADVENTURE_GARAGE:NATIVE_MUSIC_HANGOUT_SLOT;
    case NATIVE_MUSIC_CAT_BOSSES:return NATIVE_MUSIC_BOSS_SLOT;
    case NATIVE_MUSIC_CAT_MENU:return s_nativeMusicMenuSlots[pos];
    case NATIVE_MUSIC_CAT_CUTSCENES:return s_nativeMusicCutsceneSlots[pos];
    case NATIVE_MUSIC_CAT_CUSTOM:return NATIVE_MUSIC_CUSTOM_BASE+pos;
    default:return -1;
    }
}
static const char *MainFreeze_MusicTargetName(int slot)
{
    if(slot==NATIVE_MUSIC_BOSS_SLOT)return "BOSS RACES";
    if(slot==NATIVE_MUSIC_HANGOUT_SLOT)return "HANGOUT HUB";
    if(slot==MAIN_MENU_LEVEL)return "MAIN MENU";
    if(slot==CREDITS_CRASH)return "END CREDITS";
    if(slot==INTRO_RACE_TODAY)return "RACE INTRO";
    if(slot==NAUGHTY_DOG_CRATE)return "NAUGHTY DOG INTRO";
    if(slot==OXIDE_ENDING)return "OXIDE ENDING";
    if(slot==OXIDE_TRUE_ENDING)return "TRUE ENDING";
    if(slot==ADVENTURE_GARAGE)return "CHARACTER SELECT";
    if(slot>=NATIVE_MUSIC_CUSTOM_BASE)
    {
        const char *name=NativeCustomTracks_Name(slot-NATIVE_MUSIC_CUSTOM_BASE);
        return name ? name : "CUSTOM TRACK";
    }
    if(slot>=0 && slot<INTRO_RACE_TODAY)
    {
        return sdata->lngStrings[data.metaDataLEV[slot].name_LNG];
    }
    return "UNKNOWN";
}
static int MainFreeze_MusicVisibleLevels(void)
{
    int left=MainFreeze_MusicTargetCount() -
        s_nativeMusicLevelPage*NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE;
    return MainFreeze_MusicMin(left>0?left:0,
                              NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE);
}
static int MainFreeze_MusicVisibleChoices(void)
{
    int left=NativeMusicSelection_GetAvailableChoiceCount(
                 s_nativeMusicSelectedLevel) -
        s_nativeMusicSongPage*NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE;
    return MainFreeze_MusicMin(left>0?left:0,
                              NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE);
}
static void MainFreeze_NativeOptionsDrawMusic(int offsetX)
{
    static const char *names[]={
        "DEFAULT MUSIC","MUSIC PACK","CHOOSE MUSIC",
        "RELOAD PACKS","BACK"
    };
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
                432+offsetX,y,190,JUSTIFY_RIGHT|WHITE);
        if(i==2)
            DecalFont_DrawLine("BY LOCATION >",432+offsetX,y,
                               FONT_SMALL,JUSTIFY_RIGHT|WHITE);
        if(i==3)
            DecalFont_DrawLine("SCAN FILES",432+offsetX,y,
                               FONT_SMALL,JUSTIFY_RIGHT|WHITE);
        if(i==4)
            MainFreeze_NativeOptionsDrawActionBinding(
                0,PLATFORM_INPUT_ACTION_TRIANGLE,offsetX,y);
    }
    MainFreeze_NativeOptionsDrawCursor(offsetX,59+row*23,18);
    MainFreeze_NativeOptionsDrawFrame("MUSIC",offsetX,181);
}
static void MainFreeze_NativeOptionsDrawMusicLevels(int offsetX)
{
    const int row=s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_LEVELS];
    for(int i=0;i<NATIVE_OPTIONS_MUSIC_CATEGORY_ROWS;i++)
    {
        int y=58+i*18;
        MainFreeze_MusicDrawFit(s_nativeMusicCategories[i],
            88+offsetX,y,325,i==NATIVE_MUSIC_CAT_CUSTOM &&
            NativeCustomTracks_Count()==0 ? GREY : ORANGE);
        if(i!=NATIVE_MUSIC_CAT_BACK)
            DecalFont_DrawLine(">",425+offsetX,y,
                               FONT_SMALL,JUSTIFY_RIGHT|WHITE);
    }
    MainFreeze_NativeOptionsDrawCursor(offsetX,55+row*18,14);
    MainFreeze_NativeOptionsDrawFrame("WHERE TO PLAY?",offsetX,194);
}
static void MainFreeze_NativeOptionsDrawMusicTargets(int offsetX)
{
    const int shown=MainFreeze_MusicVisibleLevels();
    const int row=s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_TARGETS];
    char note[128];
    if(shown==0)
        MainFreeze_MusicDrawFit("NO TRACK MODS INSTALLED",
                               78+offsetX,83,344,WHITE);
    for(int i=0;i<shown;i++)
    {
        int slot=MainFreeze_MusicTargetAt(s_nativeMusicLevelPage*
                    NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE+i);
        int y=59+i*21;
        MainFreeze_MusicDrawFit(MainFreeze_MusicTargetName(slot),
                                78+offsetX,y,185,ORANGE);
        MainFreeze_MusicDrawFit(
            NativeMusicSelection_GetLevelSelectionName(slot),
            430+offsetX,y,174,JUSTIFY_RIGHT|WHITE);
    }
    DecalFont_DrawLine("BACK",78+offsetX,59+shown*21,
                       FONT_SMALL,ORANGE);
    snprintf(note,sizeof(note),"PAGE %d/%d  LEFT / RIGHT",
             s_nativeMusicLevelPage+1,
             (MainFreeze_MusicTargetCount()+
              NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE-1)/
              NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE > 0 ?
             (MainFreeze_MusicTargetCount()+
              NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE-1)/
              NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE : 1);
    DecalFont_DrawLine(note,256+offsetX,203,
                       FONT_SMALL,JUSTIFY_CENTER|WHITE);
    MainFreeze_NativeOptionsDrawCursor(offsetX,56+row*21,16);
    MainFreeze_NativeOptionsDrawFrame(
        (char *)s_nativeMusicCategories[s_nativeMusicCategory],
        offsetX,197);
}
static void MainFreeze_NativeOptionsDrawMusicSongs(int offsetX)
{
    const int shown=MainFreeze_MusicVisibleChoices();
    const int row=s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_SONGS];
    const char *targetName=MainFreeze_MusicTargetName(
        s_nativeMusicSelectedLevel);
    char caption[100];
    for(int i=0;i<shown;i++)
    {
        int pos=s_nativeMusicSongPage*
                NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE+i;
        int choice=NativeMusicSelection_GetAvailableChoiceValue(
            s_nativeMusicSelectedLevel,pos);
        int y=59+i*21;
        MainFreeze_MusicDrawFit(
            NativeMusicSelection_GetLevelChoiceName(choice),
            78+offsetX,y,345,
            choice==NativeMusicSelection_GetLevelChoice(
                       s_nativeMusicSelectedLevel) ? ORANGE : WHITE);
    }
    DecalFont_DrawLine("BACK",78+offsetX,59+shown*21,
                       FONT_SMALL,ORANGE);
    snprintf(caption,sizeof(caption),"FOR: %.52s",targetName);
    MainFreeze_MusicDrawFit(caption,78+offsetX,35,350,WHITE);
    snprintf(caption,sizeof(caption),"PAGE %d/%d  LEFT / RIGHT",
             s_nativeMusicSongPage+1,
             (NativeMusicSelection_GetAvailableChoiceCount(
                 s_nativeMusicSelectedLevel)+
              NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE-1)/
              NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE);
    DecalFont_DrawLine(caption,256+offsetX,203,
                       FONT_SMALL,JUSTIFY_CENTER|WHITE);
    MainFreeze_NativeOptionsDrawCursor(offsetX,56+row*21,16);
    MainFreeze_NativeOptionsDrawFrame("SELECT MUSIC",offsetX,197);
}
""")
rep("""\tcase NATIVE_OPTIONS_PAGE_MUSIC_LEVELS:
\t\tMainFreeze_NativeOptionsDrawMusicLevels(offsetX);
\t\tbreak;""","""\tcase NATIVE_OPTIONS_PAGE_MUSIC_LEVELS:
\t\tMainFreeze_NativeOptionsDrawMusicLevels(offsetX);
\t\tbreak;
\tcase NATIVE_OPTIONS_PAGE_MUSIC_TARGETS:
\t\tMainFreeze_NativeOptionsDrawMusicTargets(offsetX);
\t\tbreak;""")
rep("""        s_nativeMusicLevelPage=0;
        s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_LEVELS]=0;
        MainFreeze_NativeOptionsBeginTransition(
             NATIVE_OPTIONS_PAGE_MUSIC_LEVELS,1);""","""        s_nativeMusicCategory=0;
        s_nativeMusicLevelPage=0;
        s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_LEVELS]=0;
        MainFreeze_NativeOptionsBeginTransition(
             NATIVE_OPTIONS_PAGE_MUSIC_LEVELS,1);""")
seg("static void MainFreeze_NativeOptionsInputMusicLevels(void)","static void MainFreeze_NativeOptionsCycleResolution(",r"""static void MainFreeze_NativeOptionsInputMusicLevels(void)
{
    const u32 tap=sdata->AnyPlayerTap;
    int row=s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_LEVELS];
    if(tap&BTN_UP)
    {
        MainFreeze_NativeOptionsMoveRow(NATIVE_OPTIONS_PAGE_MUSIC_LEVELS,
                                       NATIVE_OPTIONS_MUSIC_CATEGORY_ROWS,-1);
        return;
    }
    if(tap&BTN_DOWN)
    {
        MainFreeze_NativeOptionsMoveRow(NATIVE_OPTIONS_PAGE_MUSIC_LEVELS,
                                       NATIVE_OPTIONS_MUSIC_CATEGORY_ROWS,1);
        return;
    }
    if(!(tap&(BTN_CIRCLE|BTN_CROSS_one)))return;
    if(row==NATIVE_MUSIC_CAT_BACK)
    {
        MainFreeze_NativeOptionsBeginTransition(
            NATIVE_OPTIONS_PAGE_MUSIC,-1);
        return;
    }
    s_nativeMusicCategory=row;
    if(MainFreeze_MusicTargetCount()==0)
    {
        OtherFX_Play(5,1);
        return;
    }
    s_nativeMusicLevelPage=0;
    s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_TARGETS]=0;
    MainFreeze_NativeOptionsBeginTransition(
        NATIVE_OPTIONS_PAGE_MUSIC_TARGETS,1);
}
static void MainFreeze_NativeOptionsInputMusicTargets(void)
{
    const u32 tap=sdata->AnyPlayerTap;
    const int visible=MainFreeze_MusicVisibleLevels();
    const int pageCount=(MainFreeze_MusicTargetCount()+
        NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE-1)/
        NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE;
    int row=s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_TARGETS];

    if(tap&(BTN_LEFT|BTN_RIGHT))
    {
        int next=s_nativeMusicLevelPage+((tap&BTN_LEFT)?-1:1);
        if(next>=0 && next<pageCount)
        {
            s_nativeMusicLevelPage=next;
            if(row>MainFreeze_MusicVisibleLevels())
                s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_TARGETS]=0;
            OtherFX_Play(0,1);
        }
        return;
    }
    if(tap&BTN_UP)
    {
        MainFreeze_NativeOptionsMoveRow(NATIVE_OPTIONS_PAGE_MUSIC_TARGETS,
                                       visible+1,-1);
        return;
    }
    if(tap&BTN_DOWN)
    {
        MainFreeze_NativeOptionsMoveRow(NATIVE_OPTIONS_PAGE_MUSIC_TARGETS,
                                       visible+1,1);
        return;
    }
    if(!(tap&(BTN_CIRCLE|BTN_CROSS_one)))return;
    if(row>=visible)
    {
        MainFreeze_NativeOptionsBeginTransition(
            NATIVE_OPTIONS_PAGE_MUSIC_LEVELS,-1);
        return;
    }
    s_nativeMusicSelectedLevel=MainFreeze_MusicTargetAt(
        s_nativeMusicLevelPage*NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE+row);
    {
        int selected=NativeMusicSelection_GetLevelChoice(
                         s_nativeMusicSelectedLevel);
        int position=NativeMusicSelection_GetAvailableChoicePosition(
                         s_nativeMusicSelectedLevel,selected);
        s_nativeMusicSongPage=position/NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE;
        s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_SONGS]=
            position%NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE;
    }
    MainFreeze_NativeOptionsBeginTransition(
        NATIVE_OPTIONS_PAGE_MUSIC_SONGS,1);
}
static void MainFreeze_NativeOptionsInputMusicSongs(void)
{
    const u32 tap=sdata->AnyPlayerTap;
    const int pageCount=(NativeMusicSelection_GetAvailableChoiceCount(
                            s_nativeMusicSelectedLevel)+
        NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE-1)/
        NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE;
    const int visible=MainFreeze_MusicVisibleChoices();
    int row=s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_SONGS];

    if(tap&(BTN_LEFT|BTN_RIGHT))
    {
        int next=s_nativeMusicSongPage+((tap&BTN_LEFT)?-1:1);
        if(next>=0 && next<pageCount)
        {
            s_nativeMusicSongPage=next;
            if(row>MainFreeze_MusicVisibleChoices())
                s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_SONGS]=0;
            OtherFX_Play(0,1);
        }
        return;
    }
    if(tap&BTN_UP)
    {
        MainFreeze_NativeOptionsMoveRow(NATIVE_OPTIONS_PAGE_MUSIC_SONGS,
                                       visible+1,-1);
        return;
    }
    if(tap&BTN_DOWN)
    {
        MainFreeze_NativeOptionsMoveRow(NATIVE_OPTIONS_PAGE_MUSIC_SONGS,
                                       visible+1,1);
        return;
    }
    if(!(tap&(BTN_CIRCLE|BTN_CROSS_one)))return;
    if(row<visible)
    {
        int pos=s_nativeMusicSongPage*NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE+row;
        int choice=NativeMusicSelection_GetAvailableChoiceValue(
            s_nativeMusicSelectedLevel,pos);
        NativeMusicSelection_SetLevelChoice(s_nativeMusicSelectedLevel,choice);
        OtherFX_Play(1,1);
    }
    MainFreeze_NativeOptionsBeginTransition(
        NATIVE_OPTIONS_PAGE_MUSIC_TARGETS,-1);
}
""")
rep("""\tcase NATIVE_OPTIONS_PAGE_MUSIC_LEVELS:
\t\trowCount=MainFreeze_MusicVisibleLevels()+1;
\t\trowStartY=56;
\t\trowStep=21;
\t\trowHeight=16;
\t\tbreak;""","""\tcase NATIVE_OPTIONS_PAGE_MUSIC_LEVELS:
\t\trowCount=NATIVE_OPTIONS_MUSIC_CATEGORY_ROWS;
\t\trowStartY=55;
\t\trowStep=18;
\t\trowHeight=14;
\t\tbreak;
\tcase NATIVE_OPTIONS_PAGE_MUSIC_TARGETS:
\t\trowCount=MainFreeze_MusicVisibleLevels()+1;
\t\trowStartY=56;
\t\trowStep=21;
\t\trowHeight=16;
\t\tbreak;""")
rep("""\t\telse if (s_nativeOptionsPage == NATIVE_OPTIONS_PAGE_MUSIC_SONGS)
\t\t\tMainFreeze_NativeOptionsBeginTransition(
\t\t\t\tNATIVE_OPTIONS_PAGE_MUSIC_LEVELS, -1);""","""\t\telse if (s_nativeOptionsPage == NATIVE_OPTIONS_PAGE_MUSIC_SONGS)
\t\t\tMainFreeze_NativeOptionsBeginTransition(
\t\t\t\tNATIVE_OPTIONS_PAGE_MUSIC_TARGETS, -1);
\t\telse if (s_nativeOptionsPage == NATIVE_OPTIONS_PAGE_MUSIC_TARGETS)
\t\t\tMainFreeze_NativeOptionsBeginTransition(
\t\t\t\tNATIVE_OPTIONS_PAGE_MUSIC_LEVELS, -1);""")
rep("""\tcase NATIVE_OPTIONS_PAGE_MUSIC_LEVELS:
\t\tMainFreeze_NativeOptionsInputMusicLevels();
\t\tbreak;""","""\tcase NATIVE_OPTIONS_PAGE_MUSIC_LEVELS:
\t\tMainFreeze_NativeOptionsInputMusicLevels();
\t\tbreak;
\tcase NATIVE_OPTIONS_PAGE_MUSIC_TARGETS:
\t\tMainFreeze_NativeOptionsInputMusicTargets();
\t\tbreak;""")
p.write_text(s,encoding="utf-8")
print("MUSIC_UI_CATEGORIES_DONE",len(s),"chars")
