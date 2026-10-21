from pathlib import Path
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
def replace(path,old,new):
 s=path.read_text(encoding="utf-8")
 n=s.count(old)
 if n!=1:raise RuntimeError(f"{path}: expected 1 anchor, got {n} {old[:75]!r}")
 path.write_text(s.replace(old,new,1),encoding="utf-8")
p=root/"include/platform/native_music_selection.h"
replace(p,"#define NATIVE_MUSIC_BOSS_SLOT 98","#define NATIVE_MUSIC_MASK_AKU_SLOT 96\n#define NATIVE_MUSIC_MASK_UKA_SLOT 97\n#define NATIVE_MUSIC_BOSS_SLOT 98")
p=root/"platform/native_music_selection.c"
replace(p,"    /* Human-readable aliases keep soundtracks editable without numbers. */", """    /* Music-song overlays, separate from SFX mask pickup IDs 0x53/0x54.
     * The CSEQ song slots inside each retail level pack are 1 and 2. */
    if (!SDL_strcasecmp(text,"mask_aku") ||
        !SDL_strcasecmp(text,"aku_aku") ||
        !SDL_strcasecmp(text,"aku_aku_theme"))
        return NATIVE_MUSIC_MASK_AKU_SLOT;
    if (!SDL_strcasecmp(text,"mask_uka") ||
        !SDL_strcasecmp(text,"uka_uka") ||
        !SDL_strcasecmp(text,"uka_uka_theme"))
        return NATIVE_MUSIC_MASK_UKA_SLOT;
    /* Human-readable aliases keep soundtracks editable without numbers. */""")
p=root/"game/MAIN/MainFreeze.c"
replace(p,"\tNATIVE_OPTIONS_MUSIC_CATEGORY_ROWS = 8,",
        "\tNATIVE_OPTIONS_MUSIC_CATEGORY_ROWS = 9,")
replace(p,'''    NATIVE_MUSIC_CAT_HUBS,
    NATIVE_MUSIC_CAT_BOSSES,''','''    NATIVE_MUSIC_CAT_HUBS,
    NATIVE_MUSIC_CAT_MASKS,
    NATIVE_MUSIC_CAT_BOSSES,''')
replace(p,'''    "ADVENTURE & HANGOUT",
    "BOSS RACES",''','''    "ADVENTURE & HANGOUT",
    "AKU / UKA MASK MUSIC",
    "BOSS RACES",''')
replace(p,'''    case NATIVE_MUSIC_CAT_HUBS:return 7;
    case NATIVE_MUSIC_CAT_BOSSES:return 1;''','''    case NATIVE_MUSIC_CAT_HUBS:return 7;
    case NATIVE_MUSIC_CAT_MASKS:return 2;
    case NATIVE_MUSIC_CAT_BOSSES:return 1;''')
replace(p,'''    case NATIVE_MUSIC_CAT_HUBS:
        if(pos<5)return GEM_STONE_VALLEY+pos;
        return pos==5?ADVENTURE_GARAGE:NATIVE_MUSIC_HANGOUT_SLOT;
    case NATIVE_MUSIC_CAT_BOSSES:''','''    case NATIVE_MUSIC_CAT_HUBS:
        if(pos<5)return GEM_STONE_VALLEY+pos;
        return pos==5?ADVENTURE_GARAGE:NATIVE_MUSIC_HANGOUT_SLOT;
    case NATIVE_MUSIC_CAT_MASKS:
        return pos ? NATIVE_MUSIC_MASK_UKA_SLOT : NATIVE_MUSIC_MASK_AKU_SLOT;
    case NATIVE_MUSIC_CAT_BOSSES:''')
replace(p,'''    if(slot==NATIVE_MUSIC_BOSS_SLOT)return "BOSS RACES";''','''    if(slot==NATIVE_MUSIC_MASK_AKU_SLOT)return "AKU AKU (MASK)";
    if(slot==NATIVE_MUSIC_MASK_UKA_SLOT)return "UKA UKA (MASK)";
    if(slot==NATIVE_MUSIC_BOSS_SLOT)return "BOSS RACES";''')
replace(p,'''        int y=58+i*18;
        MainFreeze_MusicDrawFit(s_nativeMusicCategories[i],''','''        int y=51+i*17;
        MainFreeze_MusicDrawFit(s_nativeMusicCategories[i],''')
replace(p,'''    MainFreeze_NativeOptionsDrawCursor(offsetX,55+row*18,14);
    MainFreeze_NativeOptionsDrawFrame("WHERE TO PLAY?",offsetX,194);''','''    MainFreeze_NativeOptionsDrawCursor(offsetX,48+row*17,14);
    MainFreeze_NativeOptionsDrawFrame("WHERE TO PLAY?",offsetX,194);''')
replace(p,'''        rowStartY=55;
        rowStep=18;
        rowHeight=14;''','''        rowStartY=48;
        rowStep=17;
        rowHeight=14;''')
print("ENGINE_MASK_TARGETS_AND_UI=OK")
