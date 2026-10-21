from pathlib import Path
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
p=root/"platform/native_custom_music.c"
s=p.read_text(encoding="utf-8")
def rep(old,new):
 global s
 n=s.count(old)
 if n!=1: raise RuntimeError(f"Expected one anchor, found {n}: {old[:115]!r}")
 s=s.replace(old,new,1)
rep("#include <stdint.h>\n#include <stdio.h>","#include <stdint.h>\n#include <sys/stat.h>\n#include <stdio.h>")
rep("""static char s_customMusicActivePath[1024];
global_variable u64 s_hubClockFrames""","""static char s_customMusicActivePath[1024];

/* Native OGG-only mask melody overlay. Retail Aku/Uka are CSEQ song IDs
 * 1 and 2 in a per-track pack; an independent PCM voice avoids destroying
 * the playing level's CSEQ/songset or restarting the level OGG clock. */
struct NativeMaskMusicState
{
    s16 *pcm;
    int frameCount;
    int channels;
    int songID;
    u64 positionFp;
    u32 stepFp;
    int active;
    int paused;
};
static struct NativeMaskMusicState s_maskMusic;
static void NativeCustomMusic_MaskStopNoLock(void)
{
    free(s_maskMusic.pcm);
    memset(&s_maskMusic,0,sizeof(s_maskMusic));
}
global_variable u64 s_hubClockFrames""")
rep("""internal void NativeCustomMusic_StopNoLock(void)
{
	if (s_customMusic.pcm""","""internal void NativeCustomMusic_StopNoLock(void)
{
    NativeCustomMusic_MaskStopNoLock();
	if (s_customMusic.pcm""")
rep("""internal int NativeCustomMusic_FileExists(const char *path)
{""","""/* Soundtrack package replacement for the two mask CSEQ melodies.
 * Missing or unusable files fall back to normal retail CSEQ masks. */
int NativeCustomMusic_TryStartMaskCue(int songID)
{
    struct NativeMusicSelectionResolved selected;
    char path[1536];
    struct stat st;
    s16 *pcm=NULL;
    int frames=0,channels=0,rate=0;
    int slot=songID==1 ? NATIVE_MUSIC_MASK_AKU_SLOT :
             songID==2 ? NATIVE_MUSIC_MASK_UKA_SLOT : -1;
    if(slot<0 ||
       NativeMusicSelection_Resolve(slot,&selected)!=NATIVE_MUSIC_SOURCE_OGG ||
       !selected.path[0] ||
       !NativeAssets_BuildPath(selected.path,path,sizeof(path)) ||
       stat(path,&st)!=0 || st.st_size<=0 ||
       st.st_size>24*1024*1024)
        return 0;

    if(!NativeCustomMusic_LoadOgg(path,&pcm,&frames,&channels,&rate))
        return 0;
    if(frames<=0 || rate<=0 || (s64)frames>(s64)rate*240)
    {
        free(pcm);
        return 0;
    }
    NativeAudio_LockOutput();
    NativeCustomMusic_MaskStopNoLock();
    s_maskMusic.pcm=pcm;
    s_maskMusic.frameCount=frames;
    s_maskMusic.channels=channels;
    s_maskMusic.songID=songID;
    s_maskMusic.stepFp=(u32)(((u64)rate<<CUSTOM_MUSIC_FP_SHIFT)/
                            CUSTOM_MUSIC_OUTPUT_RATE);
    if(!s_maskMusic.stepFp)s_maskMusic.stepFp=1;
    s_maskMusic.active=1;
    if(s_customMusic.active)s_customMusic.maskMuted=1;
    NativeAudio_UnlockOutput();
    Platform_Log("[Music] %s mask OGG override started: %s\\n",
                 songID==1?"Aku":"Uka",selected.path);
    return 1;
}
void NativeCustomMusic_StopMaskCue(int songID)
{
    NativeAudio_LockOutput();
    if(s_maskMusic.active &&
       (!songID || s_maskMusic.songID==songID))
    {
        NativeCustomMusic_MaskStopNoLock();
        s_customMusic.maskMuted=0;
    }
    NativeAudio_UnlockOutput();
}
int NativeCustomMusic_RestartMaskCue(int songID)
{
    int found=0;
    NativeAudio_LockOutput();
    if(s_maskMusic.active && s_maskMusic.songID==songID)
    {
        s_maskMusic.positionFp=0;
        s_maskMusic.paused=0;
        found=1;
    }
    NativeAudio_UnlockOutput();
    return found;
}
internal void NativeCustomMusic_MixMaskCueNoLock(
    int *mixLeft,int *mixRight,s16 masterLeft,s16 masterRight)
{
    const struct NativeMaskMusicState *m=&s_maskMusic;
    u64 a,b;
    u32 frac;
    int left,right,vol;
    if(!m->active || m->paused || !m->pcm || m->frameCount<=0)
        return;
    a=(m->positionFp>>CUSTOM_MUSIC_FP_SHIFT)%(u64)m->frameCount;
    b=(a+1)%(u64)m->frameCount;
    frac=(u32)(m->positionFp & (CUSTOM_MUSIC_FP_ONE-1));
    if(m->channels==1)
    {
        left=m->pcm[a]+(int)(((s64)(m->pcm[b]-m->pcm[a])*frac)>>
                              CUSTOM_MUSIC_FP_SHIFT);
        right=left;
    }
    else
    {
        left=m->pcm[a*2]+(int)(((s64)(m->pcm[b*2]-m->pcm[a*2])*frac)>>
                              CUSTOM_MUSIC_FP_SHIFT);
        right=m->pcm[a*2+1]+
            (int)(((s64)(m->pcm[b*2+1]-m->pcm[a*2+1])*frac)>>
                   CUSTOM_MUSIC_FP_SHIFT);
    }
    vol=(sdata->vol_Music*128)/255;
    *mixLeft+=(int)(((s64)left*vol*masterLeft)/(255*0x3fff));
    *mixRight+=(int)(((s64)right*vol*masterRight)/(255*0x3fff));
    s_maskMusic.positionFp+=s_maskMusic.stepFp;
    if((s_maskMusic.positionFp>>CUSTOM_MUSIC_FP_SHIFT)>=(u64)m->frameCount)
        s_maskMusic.positionFp%=
            ((u64)m->frameCount<<CUSTOM_MUSIC_FP_SHIFT);
}
internal int NativeCustomMusic_FileExists(const char *path)
{""")
rep("""\tif (s_customMusic.active)
\t{
\t\ts_customMusic.paused = paused != 0;
\t}

\tNativeAudio_UnlockOutput();
}""","""\tif (s_customMusic.active)
\t{
\t\ts_customMusic.paused = paused != 0;
\t}
    if(s_maskMusic.active)
        s_maskMusic.paused=paused!=0;

\tNativeAudio_UnlockOutput();
}""")
rep("""\tif (s_customMusic.active)
\t{
\t\ts_customMusic.positionFp = 0;""","""\tif (s_customMusic.active)
\t{
\t\ts_customMusic.positionFp = 0;""")
# Mix masks unconditionally, even when no persistent level OGG is active.
rep("""\tif (s_hubClockActive && !s_hubClockPaused) s_hubClockFrames++;

\tif (!s_customMusic.active || s_customMusic.paused)""","""\tif (s_hubClockActive && !s_hubClockPaused) s_hubClockFrames++;

    NativeCustomMusic_MixMaskCueNoLock(
        mixLeft,mixRight,masterLeft,masterRight);
\tif (!s_customMusic.active || s_customMusic.paused)""")
rep("""\t/* Release the mute automatically when the original mask CSEQ ends. */
\tif (!maskPlaying) s_customMusic.maskMuted = 0;""","""    if(s_maskMusic.active)maskPlaying=1;
\t/* Release the mute automatically when the original mask CSEQ ends. */
\tif (!maskPlaying) s_customMusic.maskMuted = 0;""")
p.write_text(s,encoding="utf-8")
h=root/"include/platform/native_custom_music.h"
s=h.read_text(encoding="utf-8")
anchor="int NativeCustomMusic_TryStartLevel(int levelID);"
if s.count(anchor)!=1:raise RuntimeError("Header anchor")
s=s.replace(anchor,anchor+"\nint NativeCustomMusic_TryStartMaskCue(int songID);\nvoid NativeCustomMusic_StopMaskCue(int songID);\nint NativeCustomMusic_RestartMaskCue(int songID);")
h.write_text(s,encoding="utf-8")
c=root/"game/HOWL/HOWL_CseqMusic.c"
s=c.read_text(encoding="utf-8")
old="""\tif (sdata->boolAudioEnabled == 0)
\t{
\t\treturn 0;
\t}
#if defined(CTR_CSEQ_LIBERATION)
\tif (songID == 0"""
new="""\tif (sdata->boolAudioEnabled == 0)
\t{
\t\treturn 0;
\t}
#ifdef CTR_NATIVE
    /* Only override the mask melody. Retail mask pickup SFX stay intact.
     * Preserve the Music_Adjust 0/1/2 state transitions. */
    if((songID==CSEQ_SONG_AKU || songID==CSEQ_SONG_UKA) &&
       NativeCustomMusic_TryStartMaskCue(songID))
        return 1;
#endif
#if defined(CTR_CSEQ_LIBERATION)
\tif (songID == 0"""
if s.count(old)!=1: raise RuntimeError("Cseq Start injection anchor not found")
s=s.replace(old,new,1)
anchor="""void CseqMusic_Stop(u16 songID)
{
\tint i;
\tstruct Song *song;
"""
if s.count(anchor)!=1:raise RuntimeError("Cseq stop injection anchor not found")
s=s.replace(anchor,anchor+"""
#ifdef CTR_NATIVE
    if(songID==CSEQ_SONG_AKU || songID==CSEQ_SONG_UKA)
        NativeCustomMusic_StopMaskCue(songID);
#endif
""",1)
anchor="""void CseqMusic_Restart(u16 songID, int p2)
{
\tint i;
\tstruct Song *song;
"""
if s.count(anchor)!=1:raise RuntimeError("Cseq restart injection missing")
s=s.replace(anchor,anchor+"""
#ifdef CTR_NATIVE
    if((songID==CSEQ_SONG_AKU || songID==CSEQ_SONG_UKA) &&
       NativeCustomMusic_RestartMaskCue(songID))
        return;
#endif
""",1)
c.write_text(s,encoding="utf-8")
print("OGG_MASK_OVERLAY_ENGINE_PATCHED",p.name,h.name,c.name)
