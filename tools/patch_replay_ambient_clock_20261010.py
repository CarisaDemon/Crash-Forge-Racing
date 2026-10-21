"""QA-only deterministic replay ambient VBlank fix; do NOT change normal game."""
from pathlib import Path
import hashlib,shutil
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
files={
 'include/platform/native_replay_scheduler.h':'809c10b5430cb10f834f5648a92b921f6d2ce9ee35b5abd66f4047e39bd94507',
 'platform/native_replay_scheduler.c':'c17c5ece0939ed284fcad3e43603e1ddb2c0116d9f608c14d487c48cb100b86d',
 'platform/native_platform.c':'8d40e341c5f6886c8aebdec719bc33278f1e04304bbae00d761a116b81b744d5'
}
bytesmap={}
for name,sha in files.items():
 p=root/name
 old=p.read_bytes()
 assert hashlib.sha256(old).hexdigest()==sha, 'Aborting: concurrent source edits '+str(p)
 bytesmap[name]=old
def replace(name,old,new):
 data=bytesmap[name]
 eol=b'\r\n' if b'\r\n' in data else b'\n'
 x=old.encode('ascii').replace(b'\n',eol)
 y=new.encode('ascii').replace(b'\n',eol)
 assert data.count(x)==1,'Patch anchor expected exactly once '+name+':'+old[:72]
 bytesmap[name]=data.replace(x,y,1)
h='include/platform/native_replay_scheduler.h'
replace(h,
'void NativeReplayScheduler_RecordVSyncPacket(int emittedVBlanks);',
'''void NativeReplayScheduler_RecordVSyncPacket(int emittedVBlanks);
/* Only for opt-in replay QA: capture autonomous 60 Hz VBlank callbacks
 * produced by the host clock between explicit retail VSync calls. */
int NativeReplayScheduler_ConsumeAmbientVBlankPacket(int *emittedVBlanks);
void NativeReplayScheduler_RecordAmbientVBlankPacket(int emittedVBlanks);''')
c='platform/native_replay_scheduler.c'
replace(c,'int NativeReplayScheduler_ConsumeFrameElapsedTimeMS(int *elapsedTimeMS)',
'''/* Host-clock VBlanks fired in Platform_WaitForHighRefreshFrame are not
 * represented by an explicit VSync() call. Before this optional QA fix,
 * input replay diverged on frame zero even with a successful checkpoint
 * restore (frameTimer_VsyncCallback advanced by two real-time ticks).
 * Preserve zero-count packets: most Unlimited frames have no VBlank.
 * Keep legacy recording/playback untouched unless opted-in by test marker. */
static int NativeReplayScheduler_AmbientClockQaEnabled(void)
{
    static int tested, enabled;
    if(!tested)
    {
        FILE *f=fopen("debug/perf.replay_clock_qa.enable","rb");
        enabled=(f!=NULL);
        if(f)fclose(f);
        tested=1;
        if(enabled)
            Platform_Log("[CTR Replay QA] autonomous VBlank packet capture enabled\\\\n");
    }
    return enabled;
}
int NativeReplayScheduler_ConsumeAmbientVBlankPacket(int *emittedVBlanks)
{
    if(s_mode!=NATIVE_REPLAY_MODE_PLAYBACK || !s_beginOpen ||
       emittedVBlanks==NULL || !NativeReplayScheduler_AmbientClockQaEnabled())
        return 0;
    if(s_frameVBlankPacketCount>=s_pendingRecord.vblankPacketCount)
    {
        s_vblankPlaybackMismatch=1;
        *emittedVBlanks=0;
        return 1;
    }
    /* 0 is valid and necessary for deterministic host presentation frames. */
    const u32 count=s_pendingRecord.vblankPackets[s_frameVBlankPacketCount++];
    s_frameVBlankTotal+=count;
    *emittedVBlanks=(int)count;
    return 1;
}
void NativeReplayScheduler_RecordAmbientVBlankPacket(int emittedVBlanks)
{
    if(s_mode!=NATIVE_REPLAY_MODE_RECORD || !s_beginOpen ||
       !NativeReplayScheduler_AmbientClockQaEnabled())
        return;
    if(emittedVBlanks<0 || emittedVBlanks>0xffff ||
       s_frameVBlankPacketCount>=NATIVE_REPLAY_MAX_VSYNC_PACKETS)
    {
        s_vblankPacketOverflow=1;
        return;
    }
    s_pendingRecord.vblankPackets[s_frameVBlankPacketCount++]=(u16)emittedVBlanks;
    s_frameVBlankTotal+=(u32)emittedVBlanks;
}

int NativeReplayScheduler_ConsumeFrameElapsedTimeMS(int *elapsedTimeMS)''')
p='platform/native_platform.c'
replace(p,
'''internal int Native_CatchUpDueVBlanks(void)
{
\tint emittedVBlanks = 0;

\tNative_EnsureVBlankTarget();''',
'''/* True only while an explicit VSync / WaitUntilVBlank owns this call.
 * Those calls already encode their combined catchup count in replay data,
 * so do not emit an additional ambient packet for the same VBlanks. */
static int s_nativeExplicitReplayVSyncGuard;

internal int Native_CatchUpDueVBlanks(void)
{
\tint emittedVBlanks = 0;

#if defined(CTR_INTERNAL)
\tif(!s_nativeExplicitReplayVSyncGuard &&
\t   NativeReplayScheduler_ConsumeAmbientVBlankPacket(&emittedVBlanks))
\t{
\t\tNative_EnsureVBlankTarget();
\t\tfor(int i=0;i<emittedVBlanks;++i)
\t\t{
\t\t\tNative_EmitVBlank();
\t\t\tNative_AdvanceVBlankTarget();
\t\t}
\t\treturn emittedVBlanks;
\t}
#endif
\tNative_EnsureVBlankTarget();''')
replace(p,
'''\treturn emittedVBlanks;
}

internal void Native_AdvanceHighRefreshFrameTarget(void)''',
'''#if defined(CTR_INTERNAL)
\tif(!s_nativeExplicitReplayVSyncGuard)
\t\tNativeReplayScheduler_RecordAmbientVBlankPacket(emittedVBlanks);
#endif
\treturn emittedVBlanks;
}

internal void Native_AdvanceHighRefreshFrameTarget(void)''')
replace(p,
'''\temittedVBlanks += Native_CatchUpDueVBlanks();

\tfor (s32 i = 0; i < requestedVBlanks; i++)''',
'''#if defined(CTR_INTERNAL)
\ts_nativeExplicitReplayVSyncGuard = 1;
#endif
\temittedVBlanks += Native_CatchUpDueVBlanks();
#if defined(CTR_INTERNAL)
\ts_nativeExplicitReplayVSyncGuard = 0;
#endif

\tfor (s32 i = 0; i < requestedVBlanks; i++)''')
replace(p,
'''\temittedVBlanks += Native_CatchUpDueVBlanks();

\twhile (s_nativeVBlankCount < targetVBlank)''',
'''#if defined(CTR_INTERNAL)
\ts_nativeExplicitReplayVSyncGuard = 1;
#endif
\temittedVBlanks += Native_CatchUpDueVBlanks();
#if defined(CTR_INTERNAL)
\ts_nativeExplicitReplayVSyncGuard = 0;
#endif

\twhile (s_nativeVBlankCount < targetVBlank)''')
backupdir=root/'backups'/'replay_ambient_clock_20261010'
assert not backupdir.exists(),'Refusing duplicate experiment backup'
backupdir.mkdir(parents=True)
manifest=[]
for name,sha in files.items():
 original=(root/name).read_bytes()
 p=backupdir/name.replace('/','_')
 shutil.copy2(root/name,p)
 assert p.read_bytes()==original
 manifest.append((name,sha))
for name,sha in files.items():
 new=bytesmap[name]
 assert hashlib.sha256(new).hexdigest()!=sha
 (root/name).write_bytes(new)
 print('REPLAY_CLOCK_PATCHED',name,'before',sha,'after',hashlib.sha256(new).hexdigest(),flush=True)
print('REPLAY_CLOCK_BACKUP',backupdir,'count',len(files),flush=True)
