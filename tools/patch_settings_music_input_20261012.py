from pathlib import Path
p=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\game\MAIN\MainFreeze.c")
s=p.read_text(encoding="utf-8")
def one(old,new):
 global s
 n=s.count(old)
 if n!=1: raise RuntimeError("Expected 1 got %d: %r"%(n,old[:90]))
 s=s.replace(old,new,1)
anchor='static void MainFreeze_NativeOptionsCycleResolution(int direction)'
assert s.count(anchor)==1
insert=r"""static void MainFreeze_NativeOptionsInputMusic(void)
{
    const u32 tap=sdata->AnyPlayerTap;
    const int row=s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC];
    if(tap & BTN_UP)
    {
        MainFreeze_NativeOptionsMoveRow(NATIVE_OPTIONS_PAGE_MUSIC,
             NATIVE_OPTIONS_MUSIC_ROOT_ROWS,-1);
        return;
    }
    if(tap & BTN_DOWN)
    {
        MainFreeze_NativeOptionsMoveRow(NATIVE_OPTIONS_PAGE_MUSIC,
             NATIVE_OPTIONS_MUSIC_ROOT_ROWS,1);
        return;
    }

    if(row==0 && (tap&(BTN_LEFT|BTN_RIGHT|BTN_CIRCLE|BTN_CROSS_one)))
    {
        int kind=NativeMusicSelection_GetDefaultSource();
        int step=(tap&BTN_LEFT)?-1:1;
        NativeMusicSelection_SetDefaultSource((kind+step+4)%4);
        OtherFX_Play(1,1);
        return;
    }
    if(row==1 && (tap&(BTN_LEFT|BTN_RIGHT|BTN_CIRCLE|BTN_CROSS_one)))
    {
        int kind=MainFreeze_MusicPackKind();
        NativeMusicSelection_CycleDefaultPack(
             kind,(tap&BTN_LEFT)?-1:1);
        OtherFX_Play(1,1);
        return;
    }
    if(!(tap&(BTN_CIRCLE|BTN_CROSS_one))) return;

    if(row==2)
    {
        s_nativeMusicLevelPage=0;
        s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_LEVELS]=0;
        MainFreeze_NativeOptionsBeginTransition(
             NATIVE_OPTIONS_PAGE_MUSIC_LEVELS,1);
    }
    else if(row==3)
    {
        NativeMusicSelection_Reload();
        OtherFX_Play(1,1);
    }
    else if(row==4)
        MainFreeze_NativeOptionsBeginTransition(
             NATIVE_OPTIONS_PAGE_AUDIO,-1);
}

static void MainFreeze_NativeOptionsInputMusicLevels(void)
{
    const u32 tap=sdata->AnyPlayerTap;
    const int visible=MainFreeze_MusicVisibleLevels();
    const int pageCount=(MainFreeze_MusicLevelCount()+
        NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE-1)/
        NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE;
    int row=s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_LEVELS];

    if(tap&(BTN_LEFT|BTN_RIGHT))
    {
        int next=s_nativeMusicLevelPage+
                 ((tap&BTN_LEFT)?-1:1);
        if(next>=0 && next<pageCount)
        {
            s_nativeMusicLevelPage=next;
            if(row>MainFreeze_MusicVisibleLevels())
                s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_LEVELS]=0;
            OtherFX_Play(0,1);
        }
        return;
    }
    if(tap&BTN_UP)
    {
        MainFreeze_NativeOptionsMoveRow(NATIVE_OPTIONS_PAGE_MUSIC_LEVELS,
                                       visible+1,-1);
        return;
    }
    if(tap&BTN_DOWN)
    {
        MainFreeze_NativeOptionsMoveRow(NATIVE_OPTIONS_PAGE_MUSIC_LEVELS,
                                       visible+1,1);
        return;
    }
    if(!(tap&(BTN_CIRCLE|BTN_CROSS_one))) return;
    if(row>=visible)
    {
        MainFreeze_NativeOptionsBeginTransition(
             NATIVE_OPTIONS_PAGE_MUSIC,-1);
        return;
    }

    s_nativeMusicSelectedLevel=s_nativeMusicLevelPage*
        NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE+row;
    {
        int selected=NativeMusicSelection_GetLevelChoice(
                         s_nativeMusicSelectedLevel);
        s_nativeMusicSongPage=selected/
                             NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE;
        s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_SONGS]=
            selected%NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE;
    }
    MainFreeze_NativeOptionsBeginTransition(
         NATIVE_OPTIONS_PAGE_MUSIC_SONGS,1);
}

static void MainFreeze_NativeOptionsInputMusicSongs(void)
{
    const u32 tap=sdata->AnyPlayerTap;
    const int pageCount=(NativeMusicSelection_GetLevelChoiceCount()+
        NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE-1)/
        NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE;
    const int visible=MainFreeze_MusicVisibleChoices();
    int row=s_nativeOptionsRows[NATIVE_OPTIONS_PAGE_MUSIC_SONGS];
    if(tap&(BTN_LEFT|BTN_RIGHT))
    {
        int next=s_nativeMusicSongPage+
                 ((tap&BTN_LEFT)?-1:1);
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
    if(!(tap&(BTN_CIRCLE|BTN_CROSS_one))) return;
    if(row<visible)
    {
        int choice=s_nativeMusicSongPage*
                   NATIVE_OPTIONS_MUSIC_LIST_PAGE_SIZE+row;
        NativeMusicSelection_SetLevelChoice(
             s_nativeMusicSelectedLevel,choice);
        OtherFX_Play(1,1);
    }
    MainFreeze_NativeOptionsBeginTransition(
         NATIVE_OPTIONS_PAGE_MUSIC_LEVELS,-1);
}

"""
s=s.replace(anchor,insert+anchor,1)
one('''\tcase NATIVE_OPTIONS_PAGE_AUDIO:
\t\trowCount = NATIVE_OPTIONS_AUDIO_ROW_COUNT;
\t\trowStartY = 59;
\t\trowStep = 18;
\t\trowHeight = 14;
\t\tbreak;''','''\tcase NATIVE_OPTIONS_PAGE_AUDIO:
\t\trowCount = NATIVE_OPTIONS_AUDIO_ROW_COUNT;
\t\trowStartY = 59;
\t\trowStep = 18;
\t\trowHeight = 14;
\t\tbreak;
\tcase NATIVE_OPTIONS_PAGE_MUSIC:
\t\trowCount=NATIVE_OPTIONS_MUSIC_ROOT_ROWS;
\t\trowStartY=59;
\t\trowStep=23;
\t\trowHeight=18;
\t\tbreak;
\tcase NATIVE_OPTIONS_PAGE_MUSIC_LEVELS:
\t\trowCount=MainFreeze_MusicVisibleLevels()+1;
\t\trowStartY=56;
\t\trowStep=21;
\t\trowHeight=16;
\t\tbreak;
\tcase NATIVE_OPTIONS_PAGE_MUSIC_SONGS:
\t\trowCount=MainFreeze_MusicVisibleChoices()+1;
\t\trowStartY=56;
\t\trowStep=21;
\t\trowHeight=16;
\t\tbreak;''')
one('''\t\tif (s_nativeOptionsPage == NATIVE_OPTIONS_PAGE_CONTROLS)
\t\t\t{
\t\t\t\ts_nativeControlsRow =
\t\t\t\t\t(s_nativeControlsView == NATIVE_CONTROLS_VIEW_REMAP) ?
\t\t\t\t\t(s_nativeControlsScroll + i) : i;
\t\t\t}
\t\t\telse''','''\t\tif (s_nativeOptionsPage == NATIVE_OPTIONS_PAGE_CONTROLS)
\t\t\t{
\t\t\t\ts_nativeControlsRow =
\t\t\t\t\t(s_nativeControlsView == NATIVE_CONTROLS_VIEW_REMAP) ?
\t\t\t\t\t(s_nativeControlsScroll + i) : i;
\t\t\t}
\t\t\telse''')
# Navigate BACK one page at a time from deepest Music pages.
one('''\t\tOtherFX_Play(1, 1);
\t\tif (s_nativeOptionsPage == NATIVE_OPTIONS_PAGE_ADVANCED_GRAPHICS)
\t\t\tMainFreeze_NativeOptionsBeginTransition(
\t\t\t\tNATIVE_OPTIONS_PAGE_GRAPHICS, -1);
\t\telse
\t\t\tMainFreeze_NativeOptionsBeginTransition(
\t\t\t\tNATIVE_OPTIONS_PAGE_ROOT, -1);''','''\t\tOtherFX_Play(1, 1);
\t\tif (s_nativeOptionsPage == NATIVE_OPTIONS_PAGE_ADVANCED_GRAPHICS)
\t\t\tMainFreeze_NativeOptionsBeginTransition(
\t\t\t\tNATIVE_OPTIONS_PAGE_GRAPHICS, -1);
\t\telse if (s_nativeOptionsPage == NATIVE_OPTIONS_PAGE_MUSIC_SONGS)
\t\t\tMainFreeze_NativeOptionsBeginTransition(
\t\t\t\tNATIVE_OPTIONS_PAGE_MUSIC_LEVELS, -1);
\t\telse if (s_nativeOptionsPage == NATIVE_OPTIONS_PAGE_MUSIC_LEVELS)
\t\t\tMainFreeze_NativeOptionsBeginTransition(
\t\t\t\tNATIVE_OPTIONS_PAGE_MUSIC, -1);
\t\telse if (s_nativeOptionsPage == NATIVE_OPTIONS_PAGE_MUSIC)
\t\t\tMainFreeze_NativeOptionsBeginTransition(
\t\t\t\tNATIVE_OPTIONS_PAGE_AUDIO, -1);
\t\telse
\t\t\tMainFreeze_NativeOptionsBeginTransition(
\t\t\t\tNATIVE_OPTIONS_PAGE_ROOT, -1);''')
one('''\tcase NATIVE_OPTIONS_PAGE_AUDIO:
\t\tMainFreeze_NativeOptionsInputAudio();
\t\tbreak;''','''\tcase NATIVE_OPTIONS_PAGE_AUDIO:
\t\tMainFreeze_NativeOptionsInputAudio();
\t\tbreak;
\tcase NATIVE_OPTIONS_PAGE_MUSIC:
\t\tMainFreeze_NativeOptionsInputMusic();
\t\tbreak;
\tcase NATIVE_OPTIONS_PAGE_MUSIC_LEVELS:
\t\tMainFreeze_NativeOptionsInputMusicLevels();
\t\tbreak;
\tcase NATIVE_OPTIONS_PAGE_MUSIC_SONGS:
\t\tMainFreeze_NativeOptionsInputMusicSongs();
\t\tbreak;''')
p.write_text(s,encoding="utf-8")
print("MUSIC_NAVIGATION_APPLIED",len(s))
