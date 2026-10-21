from pathlib import Path
r=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
p=r/"game/230/MM_Mods.c"
s=p.read_text(encoding="utf-8")
def replace(old,new):
 global s
 n=s.count(old)
 if n!=1: raise RuntimeError("Expected one block; found %d: %r"%(n,old[:100]))
 s=s.replace(old,new,1)
def insert_before(anchor,code):
 global s
 n=s.count(anchor)
 if n!=1: raise RuntimeError("Anchor count %d for %r"%(n,anchor[:100]))
 s=s.replace(anchor,code+"\n"+anchor,1)
replace("#include <platform/native_mod_packages.h>","#include <platform/native_mod_packages.h>\n#include <platform/native_custom_tracks.h>")
insert_before("#define NATIVE_MODS_BUTTON_W 64", """#define NATIVE_MODS_MUSIC_OGG 1
#define NATIVE_MODS_MUSIC_CSEQ 2
#define NATIVE_MODS_TRACK_CATEGORY 3""")
insert_before("static struct NativeInstalledMod s_nativeInstalledMods",r"""/* Management records are separate from the native track/audio playback
 * registries. Disabled packs must remain in the UI for re-enabling. */
struct NativeManagedPack
{
    char slug[64];
    char displayName[80];
    char iniPath[1536];
    int enabled;
    int kind;
    int songCount;
    int formatOK;
};
static struct NativeManagedPack s_nativeTrackPacks[NATIVE_MODS_MAX_TRACKS];
static int s_nativeTrackPackCount;
static struct NativeManagedPack s_nativeMusicPacks[NATIVE_MODS_MAX_MUSIC];
static int s_nativeMusicPackCount;
static int s_nativeTrackPage, s_nativeTrackRow;
static int s_nativeOggPage, s_nativeOggRow;
static int s_nativeCseqPage, s_nativeCseqRow;
""")
insert_before("static void MM_Mods_ScanInstalled(void)",r"""/* music.ini is a per-pack module:
 * [forge_mod] id=web_id / type=Music
 * [music] name=... / format=ogg|cseq / enabled=true
 * Songs are allowed in the module root or tracks/ or music/.
 * Level-by-level soundtrack assignment is intentionally left to Settings.
 */
static int MM_Mods_HasExtension(const char *name, const char *extension)
{
    size_t len = strlen(name), suffix = strlen(extension);
    return len > suffix &&
           MM_Mods_EqualsIgnoreCase(name + len - suffix, extension);
}

static int MM_Mods_CountMusicFiles(const char *folder, int kind, int depth)
{
    DIR *dir = opendir(folder);
    struct dirent *ent;
    int count = 0;
    if (!dir) return 0;

    while ((ent = readdir(dir)) != NULL && count < 999)
    {
        char path[1600];
        struct stat st;
        const char *name = ent->d_name;
        if (!strcmp(name, ".") || !strcmp(name, ".."))
            continue;
        if (snprintf(path, sizeof(path), "%s/%s", folder, name)
            >= (int)sizeof(path) || stat(path, &st) != 0)
            continue;

        if (S_ISREG(st.st_mode))
        {
            if ((kind == NATIVE_MODS_MUSIC_OGG &&
                 MM_Mods_HasExtension(name, ".ogg")) ||
                (kind == NATIVE_MODS_MUSIC_CSEQ &&
                 MM_Mods_HasExtension(name, ".cseq")))
                ++count;
        }
        else if (depth > 0 && S_ISDIR(st.st_mode) &&
                 (MM_Mods_EqualsIgnoreCase(name, "music") ||
                  MM_Mods_EqualsIgnoreCase(name, "tracks") ||
                  MM_Mods_EqualsIgnoreCase(name, "songs")))
            count += MM_Mods_CountMusicFiles(path, kind, depth - 1);
    }
    closedir(dir);
    return count;
}

static int MM_Mods_ManagedCompare(const void *left, const void *right)
{
    const struct NativeManagedPack *a = left, *b = right;
    const unsigned char *x = (const unsigned char *)a->displayName;
    const unsigned char *y = (const unsigned char *)b->displayName;
    while (*x && *y)
    {
        int diff = tolower(*x) - tolower(*y);
        if (diff) return diff;
        ++x; ++y;
    }
    return (int)*x - (int)*y;
}

static void MM_Mods_AddManagedPack(const char *folder, const char *slug,
                                   const char *filename, int track)
{
    struct NativeManagedPack *pack;
    FILE *f;
    char ini[1536], line[512], section[48] = "";
    char declaredFormat[32] = "";
    int ogg, cseq;

    if (track)
    {
        if (s_nativeTrackPackCount >= NATIVE_MODS_MAX_TRACKS) return;
        pack = &s_nativeTrackPacks[s_nativeTrackPackCount];
    }
    else
    {
        if (s_nativeMusicPackCount >= NATIVE_MODS_MAX_MUSIC) return;
        pack = &s_nativeMusicPacks[s_nativeMusicPackCount];
    }

    if (snprintf(ini, sizeof(ini), "%s/%s", folder, filename)
        >= (int)sizeof(ini))
        return;
    f = fopen(ini, "rb");
    if (!f) return;
    memset(pack, 0, sizeof(*pack));
    snprintf(pack->slug, sizeof(pack->slug), "%s", slug);
    snprintf(pack->displayName, sizeof(pack->displayName), "%s", slug);
    snprintf(pack->iniPath, sizeof(pack->iniPath), "%s", ini);
    pack->enabled = 1;

    while (fgets(line, sizeof(line), f))
    {
        char *s = MM_Mods_Trim(line), *eq;
        if (!*s || *s == ';' || *s == '#') continue;
        if (*s == '[')
        {
            char *e = strchr(s, ']');
            if (!e) continue;
            *e = 0;
            snprintf(section, sizeof(section), "%s", MM_Mods_Trim(s + 1));
            continue;
        }
        if (!MM_Mods_EqualsIgnoreCase(section, track ? "track" : "music"))
            continue;
        eq = strchr(s, '=');
        if (!eq) continue;
        *eq++ = 0;
        s = MM_Mods_Trim(s);
        eq = MM_Mods_Trim(eq);
        if (MM_Mods_EqualsIgnoreCase(s, "name") ||
            MM_Mods_EqualsIgnoreCase(s, "display_name"))
            snprintf(pack->displayName, sizeof(pack->displayName), "%s", eq);
        else if (MM_Mods_EqualsIgnoreCase(s, "enabled"))
            pack->enabled = MM_Mods_ParseBool(eq, pack->enabled);
        else if (MM_Mods_EqualsIgnoreCase(s, "format") ||
                 MM_Mods_EqualsIgnoreCase(s, "source") ||
                 MM_Mods_EqualsIgnoreCase(s, "kind"))
            snprintf(declaredFormat, sizeof(declaredFormat), "%s", eq);
    }
    fclose(f);

    if (track)
    {
        pack->formatOK =
            MM_Mods_EqualsIgnoreCase(declaredFormat, "native_lev_vrm");
        pack->kind = NATIVE_MODS_TRACK_CATEGORY;
        ++s_nativeTrackPackCount;
        return;
    }

    ogg = MM_Mods_CountMusicFiles(folder, NATIVE_MODS_MUSIC_OGG, 2);
    cseq = MM_Mods_CountMusicFiles(folder, NATIVE_MODS_MUSIC_CSEQ, 2);
    if (MM_Mods_EqualsIgnoreCase(declaredFormat, "ogg"))
        pack->kind = NATIVE_MODS_MUSIC_OGG;
    else if (MM_Mods_EqualsIgnoreCase(declaredFormat, "cseq"))
        pack->kind = NATIVE_MODS_MUSIC_CSEQ;
    else if (ogg > 0 && cseq == 0)
        pack->kind = NATIVE_MODS_MUSIC_OGG;
    else if (cseq > 0 && ogg == 0)
        pack->kind = NATIVE_MODS_MUSIC_CSEQ;
    else
        return; /* Explicit format required when the module is ambiguous. */

    pack->songCount =
        pack->kind == NATIVE_MODS_MUSIC_OGG ? ogg : cseq;
    pack->formatOK = pack->songCount > 0;
    ++s_nativeMusicPackCount;
}

static void MM_Mods_ScanManagedDirectory(const char *rel, int legacyTracks)
{
    char root[1024];
    DIR *dir;
    struct dirent *ent;

    if (!NativeAssets_BuildPath(rel, root, sizeof(root)) ||
        (dir = opendir(root)) == NULL)
        return;

    while ((ent = readdir(dir)) != NULL)
    {
        char path[1200];
        const char *slug = ent->d_name;
        if (!strcmp(slug, ".") || !strcmp(slug, ".."))
            continue;
        if (snprintf(path, sizeof(path), "%s/%s", root, slug)
            >= (int)sizeof(path) ||
            !MM_Mods_IsDirectory(path))
            continue;

        if (legacyTracks)
        {
            MM_Mods_AddManagedPack(path, slug, "track.ini", 1);
            continue;
        }

        /* New modular folders use an independent immutable web ID. */
        if (NativeModPackage_IsValid(slug, "Track"))
            MM_Mods_AddManagedPack(path, slug, "track.ini", 1);
        if (NativeModPackage_IsValid(slug, "Music"))
            MM_Mods_AddManagedPack(path, slug, "music.ini", 0);
    }
    closedir(dir);
}

static void MM_Mods_ScanManagedPacks(void)
{
    s_nativeTrackPackCount = 0;
    s_nativeMusicPackCount = 0;
    MM_Mods_ScanManagedDirectory("mods", 0);
    MM_Mods_ScanManagedDirectory("mods/tracks", 1);
    if (s_nativeTrackPackCount > 1)
        qsort(s_nativeTrackPacks, (size_t)s_nativeTrackPackCount,
              sizeof(s_nativeTrackPacks[0]), MM_Mods_ManagedCompare);
    if (s_nativeMusicPackCount > 1)
        qsort(s_nativeMusicPacks, (size_t)s_nativeMusicPackCount,
              sizeof(s_nativeMusicPacks[0]), MM_Mods_ManagedCompare);

    /* Tracks installed via the modular loader appear in Arcade's
     * extended track list when the player next enters race selection. */
    NativeCustomTracks_Scan();
}
""")
replace("""    if (s_nativeWheelRow < 0) s_nativeWheelRow = 0;
}

static int MM_Mods_WriteEnabled""","""    if (s_nativeWheelRow < 0) s_nativeWheelRow = 0;

    MM_Mods_ScanManagedPacks();
}

static int MM_Mods_WriteEnabled""")
p.write_text(s,encoding="utf-8")
q=r/"platform/native_mod_packages.c"
t=q.read_text(encoding="utf-8")
old='    if (!SDL_strcasecmp(type, "Music")) return "music.ini";'
if t.count(old)!=1: raise RuntimeError("NativeModPackage Track mapping anchor missing")
t=t.replace(old,old+'\n    if (!SDL_strcasecmp(type, "Track")) return "track.ini";',1)
t=t.replace('return NULL; /* Tracks are staged until a native LEV/VRM loader exists. */','return NULL;',1)
q.write_text(t,encoding="utf-8")
print("MANAGED_SCANNERS_READY",s.count("MM_Mods_ScanManagedPacks"))
