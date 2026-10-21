from pathlib import Path
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
p=root/"platform/native_music_selection.c"
s=p.read_text(encoding="utf-8")
backup=root/"backups/ogg_named_music_manifest_20261012"
backup.mkdir(parents=True,exist_ok=True)
target=backup/"native_music_selection.c"
if target.exists(): raise RuntimeError("Source backup already exists, refusing to overwrite")
target.write_text(s,encoding="utf-8")
def once(old,new):
 global s
 n=s.count(old)
 if n!=1: raise RuntimeError(f"Patch expected exactly one location but saw {n}: {old[:95]!r}")
 s=s.replace(old,new,1)
once("""static struct NMS_Level nmsLevels[NATIVE_MUSIC_MAX_LEVELS];
static int nmsPackCount, nmsSongCount, nmsReady, nmsDefaultSource;""","""static struct NMS_Level nmsLevels[NATIVE_MUSIC_MAX_LEVELS];

/* An OGG pack can assign the same named file to multiple levels without
 * renaming or duplicating the song. Legacy one-song CSEQ manifests continue
 * to work and retain their existing target=level_XX behavior. */
#define NMS_MAX_MAPPINGS 512
struct NMS_Mapping
{
    int packIndex;
    int levelID;
    char fileName[128];
};
static struct NMS_Mapping nmsMappings[NMS_MAX_MAPPINGS];
static int nmsMappingCount;
static int nmsPackCount, nmsSongCount, nmsReady, nmsDefaultSource;""")
once("""    snprintf(song->label,sizeof(song->label),"%s / %s",pack->title,label);
    song->target=-1;""","""    /* OGG song names should be immediately recognizable in Music settings;
     * CSEQ entries are often only track.cseq, so retain their pack label. */
    if (kind==NATIVE_MUSIC_SOURCE_OGG)
        snprintf(song->label,sizeof(song->label),"%s",label);
    else
        snprintf(song->label,sizeof(song->label),"%s / %s",pack->title,label);
    song->target=-1;""")
once("""    int enabled=1;
    FILE *f;

    if (!NMS_SafeLeaf(slug)""","""    int enabled=1;
    int mappingStart=nmsMappingCount;
    FILE *f;

    if (!NMS_SafeLeaf(slug)""")
once("""        if (SDL_strcasecmp(section,"music")) continue;
        eq=strchr(s,'=');
        if (!eq) continue;
        *eq++=0;s=NMS_Trim(s);eq=NMS_Trim(eq);
        if (!SDL_strcasecmp(s,"name")""","""        if (SDL_strcasecmp(section,"music") &&
            SDL_strcasecmp(section,"levels")) continue;
        eq=strchr(s,'=');
        if (!eq) continue;
        *eq++=0;s=NMS_Trim(s);eq=NMS_Trim(eq);

        if (!SDL_strcasecmp(section,"levels"))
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
        }

        if (!SDL_strcasecmp(s,"name")""")
once("""    fclose(f);
    if (!enabled) return;

    ++nmsPackCount;""","""    fclose(f);
    if (!enabled)
    {
        nmsMappingCount=mappingStart;
        return;
    }

    ++nmsPackCount;""")
once("""        /* Do not expose empty/broken packages as selectable. */
        --nmsPackCount;
    }
}
static void NMS_ScanRoot""","""        /* Do not expose empty/broken packages as selectable. */
        --nmsPackCount;
        nmsMappingCount=mappingStart;
    }
}
static void NMS_ScanRoot""")
once("""void NativeMusicSelection_Reload(void)
{
    nmsPackCount=nmsSongCount=0;""","""void NativeMusicSelection_Reload(void)
{
    nmsPackCount=nmsSongCount=nmsMappingCount=0;""")
once("""    for(int i=0;i<nmsSongCount;i++)
    {
        const struct NMS_Song *song=&nmsSongs[i];
        if(song->source==kind &&
           !strcmp(nmsPacks[song->packIndex].slug,slug) &&
           song->target==levelID)
            return song;
    }
    for(int i=0;i<nmsSongCount;i++)
    {
        const struct NMS_Song *song=&nmsSongs[i];
        const struct NMS_Pack *pack=&nmsPacks[song->packIndex];
        if(song->source==kind && !strcmp(pack->slug,slug) &&
           pack->songCount==1) return song;
    }
    return NULL;
}
int NativeMusicSelection_Resolve""","""    /* Explicit [levels] map file names directly, allowing multi-song
     * soundtrack packs to play in every assigned level. */
    for(int m=0;m<nmsMappingCount;m++)
    {
        const struct NMS_Mapping *map=&nmsMappings[m];
        if(map->levelID!=levelID || map->packIndex<0 ||
           map->packIndex>=nmsPackCount ||
           strcmp(nmsPacks[map->packIndex].slug,slug))
            continue;

        for(int j=0;j<nmsSongCount;j++)
        {
            const struct NMS_Song *song=&nmsSongs[j];
            const char *file=strrchr(song->path,'/');
            file=file ? file+1 : song->path;
            if(song->packIndex==map->packIndex &&
               song->source==kind &&
               !SDL_strcasecmp(file,map->fileName))
                return song;
        }
    }

    /* Backwards compatibility: target=level_XX or level_XX.ogg. */
    for(int i=0;i<nmsSongCount;i++)
    {
        const struct NMS_Song *song=&nmsSongs[i];
        if(song->source==kind &&
           !strcmp(nmsPacks[song->packIndex].slug,slug) &&
           song->target==levelID)
            return song;
    }
    for(int i=0;i<nmsSongCount;i++)
    {
        const struct NMS_Song *song=&nmsSongs[i];
        const struct NMS_Pack *pack=&nmsPacks[song->packIndex];
        if(song->source==kind && !strcmp(pack->slug,slug) &&
           pack->songCount==1) return song;
    }
    return NULL;
}
int NativeMusicSelection_Resolve""")
p.write_text(s,encoding="utf-8")
print("MAPPING_SUPPORT_PATCHED")
print("SOURCE_BACKUP="+str(target))
print("MAPPING_FEATURES: numbered assignment map, multiple levels per song, existing CSEQ targets preserved, named OGG list")
