from pathlib import Path
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
p=root/"platform/native_music_selection.c"
s=p.read_text(encoding="utf-8")
def rep(old,new):
 global s
 n=s.count(old)
 if n!=1:raise RuntimeError("Cannot patch (%d): %r"%(n,old[:90]))
 s=s.replace(old,new,1)
def segment(start,end,new):
 global s
 a=s.index(start);b=s.index(end,a)
 s=s[:a]+new+"\n"+s[b:]

rep("#include <platform/native_assets.h>","#include <platform/native_assets.h>\n#include <platform/native_custom_tracks.h>")
rep("    int target;\n};\nstruct NMS_Level","    int target;\n};\nstruct NMS_Level")
rep("""struct NMS_Mapping
{
    int packIndex;
    int levelID;
    char fileName[128];
};""","""struct NMS_Mapping
{
    int packIndex;
    int levelID;                /* >=0 for a vanilla/special CTR music cue */
    char trackID[80];           /* nonempty for a native custom track */
    char fileName[128];
};
struct NMS_CustomChoice
{
    char trackID[80];
    struct NMS_Level selected;
};
static struct NMS_CustomChoice nmsCustomChoices[64];
static int nmsCustomChoiceCount;""")
rep("""    if (!SDL_strncasecmp(text,"level_",6)) text+=6;
    n=strtol(text,&end,10);""","""    /* Human-readable aliases keep soundtracks editable without numbers. */
    if (!SDL_strcasecmp(text,"boss") || !SDL_strcasecmp(text,"boss_races") ||
        !SDL_strcasecmp(text,"boss_music")) return NATIVE_MUSIC_BOSS_SLOT;
    if (!SDL_strcasecmp(text,"hangout") || !SDL_strcasecmp(text,"hangout_hub"))
        return NATIVE_MUSIC_HANGOUT_SLOT;
    if (!SDL_strcasecmp(text,"main_menu") || !SDL_strcasecmp(text,"menu"))
        return 39;
    if (!SDL_strcasecmp(text,"credits") || !SDL_strcasecmp(text,"end_credits"))
        return 44;
    if (!SDL_strcasecmp(text,"intro") || !SDL_strcasecmp(text,"race_intro"))
        return 30;
    if (!SDL_strcasecmp(text,"crate_intro")) return 41;
    if (!SDL_strcasecmp(text,"oxide_ending")) return 42;
    if (!SDL_strcasecmp(text,"oxide_true_ending")) return 43;
    if (!SDL_strncasecmp(text,"level_",6)) text+=6;
    n=strtol(text,&end,10);""")
rep("""static void NMS_Save(void)
{""","""static struct NMS_Level *NMS_TrackChoice(const char *id,int create)
{
    if(!id || !NMS_SafeLeaf(id)) return NULL;
    for(int i=0;i<nmsCustomChoiceCount;i++)
        if(!SDL_strcasecmp(id,nmsCustomChoices[i].trackID))
            return &nmsCustomChoices[i].selected;
    if(!create || nmsCustomChoiceCount >= (int)(
       sizeof(nmsCustomChoices)/sizeof(nmsCustomChoices[0])))
        return NULL;
    struct NMS_CustomChoice *c=&nmsCustomChoices[nmsCustomChoiceCount++];
    memset(c,0,sizeof(*c));
    snprintf(c->trackID,sizeof(c->trackID),"%s",id);
    NMS_ClearLevel(&c->selected);
    return &c->selected;
}
static const char *NMS_SlotTrackID(int slot)
{
    if(slot<NATIVE_MUSIC_CUSTOM_BASE ||
       slot>=NATIVE_MUSIC_CUSTOM_BASE+NATIVE_CUSTOM_TRACK_LIMIT) return NULL;
    return NativeCustomTracks_IdAt(slot-NATIVE_MUSIC_CUSTOM_BASE);
}
static struct NMS_Level *NMS_Choice(int slot,int create)
{
    if(slot>=NATIVE_MUSIC_CUSTOM_BASE)
        return NMS_TrackChoice(NMS_SlotTrackID(slot),create);
    return slot>=0 && slot<NATIVE_MUSIC_CUSTOM_BASE ? &nmsLevels[slot] : NULL;
}
static int NMS_ParseChoiceValue(char *value,struct NMS_Level *v)
{
    char *p1,*p2;
    int mode;
    if(!v || !value) return 0;
    mode=atoi(value);
    if(mode<0 || mode>NATIVE_MUSIC_SOURCE_CSEQ) return 0;
    p1=strchr(value,'|');if(!p1) return 0;
    *p1++=0;
    p2=strchr(p1,'|');if(!p2) return 0;
    *p2++=0;
    if((*p1 && !NMS_SafeLeaf(p1)) || strstr(p2,"..") ||
       strchr(p2,'|') || strchr(p2,'\\\\') ||
       strchr(p2,'\\r') || strchr(p2,'\\n')) return 0;
    NMS_ClearLevel(v);
    v->choice=mode;
    snprintf(v->pack,sizeof(v->pack),"%s",p1);
    snprintf(v->path,sizeof(v->path),"%s",p2);
    return 1;
}
static void NMS_Save(void)
{""")
rep("""    for (int i=0;i<NATIVE_MUSIC_MAX_LEVELS;i++)
    {
        const struct NMS_Level *v=&nmsLevels[i];
        if (v->choice!=NATIVE_MUSIC_SOURCE_DEFAULT)
            fprintf(f,"level_%02d=%d|%s|%s\\n",i,v->choice,v->pack,v->path);
    }
    fclose(f);""","""    for(int i=0;i<NATIVE_MUSIC_CUSTOM_BASE;i++)
    {
        const struct NMS_Level *v=&nmsLevels[i];
        if(v->choice!=NATIVE_MUSIC_SOURCE_DEFAULT)
            fprintf(f,"level_%02d=%d|%s|%s\\n",i,v->choice,v->pack,v->path);
    }
    /* Keep saved custom choices by stable track ID even if a track is
     * temporarily uninstalled. Its entry stays dormant, never misassigned. */
    for(int i=0;i<nmsCustomChoiceCount;i++)
    {
        const struct NMS_CustomChoice *c=&nmsCustomChoices[i];
        const struct NMS_Level *v=&c->selected;
        if(v->choice!=NATIVE_MUSIC_SOURCE_DEFAULT)
            fprintf(f,"custom_%s=%d|%s|%s\\n",
                    c->trackID,v->choice,v->pack,v->path);
    }
    fclose(f);""")
segment("static void NMS_Load(void)","static void NMS_AddSong(",r"""static void NMS_Load(void)
{
    FILE *f;
    char line[1600];
    nmsDefaultSource=NATIVE_MUSIC_SOURCE_EXISTING;
    nmsDefaultOgg[0]=nmsDefaultCseq[0]=0;
    nmsCustomChoiceCount=0;
    for(int i=0;i<NATIVE_MUSIC_MAX_LEVELS;i++)
        NMS_ClearLevel(&nmsLevels[i]);
    f=fopen(NMS_FILE,"rb");
    if(!f)return;
    while(fgets(line,sizeof(line),f))
    {
        char *eq,*key,*val;
        int id;
        key=NMS_Trim(line);
        eq=strchr(key,'=');
        if(!eq)continue;
        *eq++=0;key=NMS_Trim(key);val=NMS_Trim(eq);
        if(!strcmp(key,"default_source"))
        {
            int n=atoi(val);
            if(n>=0 && n<=NATIVE_MUSIC_SOURCE_CSEQ)
                nmsDefaultSource=n;
        }
        else if(!strcmp(key,"default_ogg") && NMS_SafeLeaf(val))
            snprintf(nmsDefaultOgg,sizeof(nmsDefaultOgg),"%s",val);
        else if(!strcmp(key,"default_cseq") && NMS_SafeLeaf(val))
            snprintf(nmsDefaultCseq,sizeof(nmsDefaultCseq),"%s",val);
        else if(!strncmp(key,"custom_",7))
            NMS_ParseChoiceValue(val,NMS_TrackChoice(key+7,1));
        else if(!strncmp(key,"level_",6))
        {
            id=NMS_Target(key);
            if(id>=0 && id<NATIVE_MUSIC_CUSTOM_BASE)
                NMS_ParseChoiceValue(val,&nmsLevels[id]);
        }
    }
    fclose(f);
}
""")
rep('char section[48]="",specified[128]="";','char section[48]="",specified[128]="";\n    char declaredCustom[80]="";')
rep("""        if (SDL_strcasecmp(section,"music") &&
            SDL_strcasecmp(section,"levels")) continue;""","""        if (SDL_strcasecmp(section,"music") &&
            SDL_strcasecmp(section,"levels") &&
            SDL_strcasecmp(section,"custom_tracks")) continue;""")
rep("""        if (!SDL_strcasecmp(section,"levels"))
        {
            int id=NMS_Target(s);
            const char *dot=strrchr(eq,'.');
            if (id>=0 && NMS_SafeLeaf(eq) && dot &&
                NMS_Kind(dot+1)>=0 && nmsMappingCount<NMS_MAX_MAPPINGS)
            {
                struct NMS_Mapping *mapping=&nmsMappings[nmsMappingCount++];
                mapping->packIndex=nmsPackCount;
                mapping->levelID=id;
                snprintf(mapping->fileName,sizeof(mapping->fileName),
                         "%s",eq);
            }
            continue;
        }""","""        if(!SDL_strcasecmp(section,"levels") ||
           !SDL_strcasecmp(section,"custom_tracks"))
        {
            int custom=!SDL_strcasecmp(section,"custom_tracks");
            const char *track=s;
            const char *dot=strrchr(eq,'.');
            int id=-1;
            if(!custom && !SDL_strncasecmp(s,"custom:",7))
            { custom=1; track=s+7; }
            if(!custom) id=NMS_Target(s);
            if((custom ? NMS_SafeLeaf(track) : (id>=0)) &&
               NMS_SafeLeaf(eq) && dot && NMS_Kind(dot+1)>=0 &&
               nmsMappingCount<NMS_MAX_MAPPINGS)
            {
                struct NMS_Mapping *m=&nmsMappings[nmsMappingCount++];
                memset(m,0,sizeof(*m));
                m->packIndex=nmsPackCount;
                m->levelID=custom ? -1 : id;
                if(custom)snprintf(m->trackID,sizeof(m->trackID),"%s",track);
                snprintf(m->fileName,sizeof(m->fileName),"%s",eq);
            }
            continue;
        }""")
rep("""        else if (!SDL_strcasecmp(s,"target"))
            pack->target=NMS_Target(eq);""","""        else if (!SDL_strcasecmp(s,"target"))
        {
            if(!SDL_strncasecmp(eq,"custom:",7) &&
               NMS_SafeLeaf(eq+7))
                snprintf(declaredCustom,sizeof(declaredCustom),"%s",eq+7);
            else
                pack->target=NMS_Target(eq);
        }""")
rep("""    if (pack->target>=0)
    {
        for (int j=0;j<nmsSongCount;j++)
        {""","""    if(declaredCustom[0] && NMS_SafeLeaf(specified) &&
       nmsMappingCount<NMS_MAX_MAPPINGS)
    {
        struct NMS_Mapping *m=&nmsMappings[nmsMappingCount++];
        memset(m,0,sizeof(*m));
        m->packIndex=(int)(pack-nmsPacks);
        m->levelID=-1;
        snprintf(m->trackID,sizeof(m->trackID),"%s",declaredCustom);
        snprintf(m->fileName,sizeof(m->fileName),"%s",specified);
    }

    if (pack->target>=0)
    {
        for (int j=0;j<nmsSongCount;j++)
        {""")
# explicit helper before NMS actual pack
rep("static int NMS_ActualPack(int kind,int nth)","""/* A conditional song linked ONLY to custom tracks must not leak
 * into the vanilla song list, nor show up if its track is absent. */
static int NMS_SongLinkMatch(const struct NMS_Song *song,
                             const struct NMS_Mapping *m)
{
    const char *leaf=strrchr(song->path,'/');
    leaf=leaf ? leaf+1 : song->path;
    return m->packIndex==song->packIndex &&
           !SDL_strcasecmp(leaf,m->fileName);
}
static int NMS_SongVisibleAt(const struct NMS_Song *song,int slot)
{
    int custom=0,vanilla=0,match=0;
    const char *current=NMS_SlotTrackID(slot);
    if(slot>=NATIVE_MUSIC_CUSTOM_BASE && !current) return 0;
    for(int i=0;i<nmsMappingCount;i++)
    {
        const struct NMS_Mapping *m=&nmsMappings[i];
        if(!NMS_SongLinkMatch(song,m)) continue;
        if(m->trackID[0])
        {
            custom=1;
            if(current && !SDL_strcasecmp(current,m->trackID))
                match=1;
        }
        else vanilla=1;
    }
    if(slot>=NATIVE_MUSIC_CUSTOM_BASE)
        return !custom || match;
    return !custom || vanilla;
}
static int NMS_SongVisibleAnywhere(const struct NMS_Song *song)
{
    if(NMS_SongVisibleAt(song,0)) return 1;
    for(int i=0;i<NativeCustomTracks_Count();i++)
        if(NMS_SongVisibleAt(song,NATIVE_MUSIC_CUSTOM_BASE+i))
            return 1;
    return 0;
}
static int NMS_ActualPack(int kind,int nth)""")
rep("""        if(packKind==kind && nth--==0) return i;""","""        if(packKind!=kind) continue;
        int visible=0;
        for(int j=0;j<nmsSongCount;j++)
            if(nmsSongs[j].packIndex==i &&
               NMS_SongVisibleAnywhere(&nmsSongs[j]))
            { visible=1; break; }
        if(visible && nth--==0) return i;""")
rep("""int NativeMusicSelection_GetSongCount(void)
{
    NativeMusicSelection_EnsureReady();
    return nmsSongCount;
}""","""int NativeMusicSelection_GetSongCount(void)
{
    int count=0;
    NativeMusicSelection_EnsureReady();
    for(int i=0;i<nmsSongCount;i++)
        if(NMS_SongVisibleAnywhere(&nmsSongs[i]))count++;
    return count;
}""")
# Keep legacy absolute getter and add filtered for UI
rep("int NativeMusicSelection_GetLevelChoiceCount(void)","""int NativeMusicSelection_GetAvailableChoiceCount(int slot)
{
    int count=3;
    NativeMusicSelection_EnsureReady();
    for(int i=0;i<nmsSongCount;i++)
        if(NMS_SongVisibleAt(&nmsSongs[i],slot)) count++;
    return count;
}
int NativeMusicSelection_GetAvailableChoiceValue(int slot,int position)
{
    NativeMusicSelection_EnsureReady();
    if(position<3) return position>=0 ? position : 0;
    position-=3;
    for(int i=0;i<nmsSongCount;i++)
    {
        if(!NMS_SongVisibleAt(&nmsSongs[i],slot)) continue;
        if(position--==0)return 3+i;
    }
    return 0;
}
int NativeMusicSelection_GetAvailableChoicePosition(int slot,int choice)
{
    int count=NativeMusicSelection_GetAvailableChoiceCount(slot);
    for(int i=0;i<count;i++)
        if(NativeMusicSelection_GetAvailableChoiceValue(slot,i)==choice)
            return i;
    return 0;
}
int NativeMusicSelection_GetLevelChoiceCount(void)""")
rep("""    v=&nmsLevels[levelID];
    if(v->choice<0) return 0;""","""    v=NMS_Choice(levelID,0);
    if(!v || v->choice<0) return 0;""")
rep("""           !strcmp(v->path,nmsSongs[i].path) &&
           !strcmp(v->pack,nmsPacks[nmsSongs[i].packIndex].slug))""","""           !strcmp(v->path,nmsSongs[i].path) &&
           NMS_SongVisibleAt(&nmsSongs[i],levelID) &&
           !strcmp(v->pack,nmsPacks[nmsSongs[i].packIndex].slug))""")
rep("""    if(levelID<0 || levelID>=NATIVE_MUSIC_MAX_LEVELS ||
       choice<0 || choice>=NativeMusicSelection_GetLevelChoiceCount()) return;
    v=&nmsLevels[levelID];""","""    if(levelID<0 || levelID>=NATIVE_MUSIC_MAX_LEVELS ||
       choice<0 || choice>=3+nmsSongCount) return;
    if(choice>=3 && !NMS_SongVisibleAt(&nmsSongs[choice-3],levelID))
        return;
    v=NMS_Choice(levelID,1);
    if(!v) return;""")
rep("""static const struct NMS_Song *NMS_FindDefaultSong(int kind,
                                                  int levelID)""","""static const struct NMS_Song *NMS_FindDefaultSong(int kind,
                                                  int levelID)""")
# Add custom mapping lookup in default song finder; replace loop check
rep("""        if(map->levelID!=levelID || map->packIndex<0 ||
           map->packIndex>=nmsPackCount ||
           strcmp(nmsPacks[map->packIndex].slug,slug))
            continue;""","""        if(map->packIndex<0 || map->packIndex>=nmsPackCount ||
           strcmp(nmsPacks[map->packIndex].slug,slug)) continue;
        if(levelID>=NATIVE_MUSIC_CUSTOM_BASE)
        {
            const char *current=NMS_SlotTrackID(levelID);
            if(!current || !map->trackID[0] ||
               SDL_strcasecmp(current,map->trackID)) continue;
        }
        else if(map->trackID[0] || map->levelID!=levelID)
            continue;""")
rep("""    /* Backwards compatibility: target=level_XX or level_XX.ogg. */
    for(int i=0;i<nmsSongCount;i++)""","""    /* A community track never receives another unrelated track's music. */
    if(levelID>=NATIVE_MUSIC_CUSTOM_BASE) return NULL;
    /* Backwards compatibility: target=level_XX or level_XX.ogg. */
    for(int i=0;i<nmsSongCount;i++)""")
rep("""        if(song->source==kind &&
           !strcmp(nmsPacks[song->packIndex].slug,slug) &&
           song->target==levelID)""","""        if(song->source==kind &&
           NMS_SongVisibleAt(song,levelID) &&
           !strcmp(nmsPacks[song->packIndex].slug,slug) &&
           song->target==levelID)""")
rep("""        if(song->source==kind && !strcmp(pack->slug,slug) &&
           pack->songCount==1) return song;""","""        if(song->source==kind && NMS_SongVisibleAt(song,levelID) &&
           !strcmp(pack->slug,slug) &&
           pack->songCount==1) return song;""")
rep("""    if(levelID>=0 && levelID<NATIVE_MUSIC_MAX_LEVELS)
        selected=&nmsLevels[levelID];""","""    if(levelID>=0 && levelID<NATIVE_MUSIC_MAX_LEVELS)
        selected=NMS_Choice(levelID,0);""")
rep("""    else song=NMS_FindDefaultSong(source,levelID);

    if(!song || !NMS_ExistsFile(song->path))
    {
        out->source=NATIVE_MUSIC_SOURCE_RETAIL;""","""    else song=NMS_FindDefaultSong(source,levelID);

    if(!song || !NMS_ExistsFile(song->path))
    {
        /* A custom track with no matching music keeps its own soundtrack
         * (or silence); it must never inherit Crash Cove's retail theme. */
        out->source=levelID>=NATIVE_MUSIC_CUSTOM_BASE ?
                    NATIVE_MUSIC_SOURCE_EXISTING :
                    NATIVE_MUSIC_SOURCE_RETAIL;""")
rep("""               !strcmp(nmsSongs[i].path,selected->path) &&
               !strcmp(nmsPacks[nmsSongs[i].packIndex].slug,
                       selected->pack))""","""               !strcmp(nmsSongs[i].path,selected->path) &&
               NMS_SongVisibleAt(&nmsSongs[i],levelID) &&
               !strcmp(nmsPacks[nmsSongs[i].packIndex].slug,
                       selected->pack))""")
p.write_text(s,encoding="utf-8")
print("NMS_PATCH_OK",len(s), "mappings and filtered choices enabled")
