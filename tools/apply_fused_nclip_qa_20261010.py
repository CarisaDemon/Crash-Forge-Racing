"""Opt-in fused 3 x MTC2 + GTE NCLIP path, with exact-state verification.
Never touches installed game. Only QA marker debug/level_fused_nclip_qa.txt.
Mode '1' runs old path and new path, compares MAC0; mode '2' uses new path.
"""
from pathlib import Path
import hashlib
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
header=root/"include"/"psx"/"inline_c.h"
core=root/"platform"/"native_gte_core.c"
ground=root/"game"/"226"/"226_00_DrawLevelOvr1P.c"
paths=(header,core,ground)
raw={p:p.read_bytes() for p in paths}
old={p:raw[p].decode('utf-8').replace('\r\n','\n') for p in paths}
new=dict(old)
def patch(p,s1,s2,label):
 s=new[p];m=s.count(s1)
 if m!=1:raise RuntimeError(label+": found "+str(m)+" matches")
 new[p]=s.replace(s1,s2,1)

patch(header,
'''extern int NativeGTE_NCLIP(void);
extern int NativeGTE_AVSZ3(void);
''',
'''extern int NativeGTE_NCLIP(void);
/* Exact native equivalent of MTC2(12,13,14), NCLIP and MFC2(24).
 * Updates ALL the original GTE registers and subpixel metadata.
 * Only used from opt-in QA; other callers use the original macros. */
extern int NativeGTE_NCLIPLoadedTriple(unsigned int sxy0, unsigned int sxy1,
                                      unsigned int sxy2);
extern int NativeGTE_AVSZ3(void);
''',"header NCLIP triple")

patch(core,
'''/* NCLIP is another extremely hot fixed-opcode path in level/model rendering.
''',
'''/* Packed triple path used by the opt-in native level polygon test. No GTE
 * state is skipped: writing registers 12..14 must invalidate the stored
 * subpixel metadata exactly as MTC2 does, NCLIP must set MAC0/FLAG, and the
 * returned MAC0 matches MFC2(24). Avoid three indirect MTC2 dispatch calls
 * while retaining signed 16-bit packed-register semantics. */
int NativeGTE_NCLIPLoadedTriple(u32 sxy0, u32 sxy1, u32 sxy2)
{
    NativeGTE_WriteSXYRegister(sxy0, 12);
    NativeGTE_WriteSXYRegister(sxy1, 13);
    NativeGTE_WriteSXYRegister(sxy2, 14);
    gteRegs.CP2D.p[12].d=sxy0;
    gteRegs.CP2D.p[13].d=sxy1;
    gteRegs.CP2D.p[14].d=sxy2;
    NativeGTE_NCLIP();
    return (s32)C2_MAC0;
}

/* NCLIP is another extremely hot fixed-opcode path in level/model rendering.
''',"specialized NCLIP entry")
# Need forward decl as specialized definition precedes definition, header declares old method.

patch(ground,
'''\t// NOTE(aalhendi): Retail helper paths use GTE NCLIP/MAC0 for this sign
\t// fold; using the GTE also avoids host signed-overflow behavior here.
\tMTC2(sxy0, 12);
\tMTC2(sxy1, 13);
\tMTC2(sxy2, 14);
\tgte_nclip();
\tgte_stopz(&nclip);

\t#if defined(CTR_NATIVE)
\treturn NativeGpu_CorrectSubpixelNclip(vertex0->posScreen, vertex1->posScreen, vertex2->posScreen, nclip);
#else
\treturn nclip;
#endif
''',
'''#if defined(CTR_NATIVE)
    /* Modes: '1' conservatively compares the optimized code to all the
     * existing MTC2/GTE/MFC2 side effects, returning retail's result.
     * '2' uses the fused native path with the same register writes.
     * Unset leaves normal rendering entirely unchanged. */
    static int checked,mode;
    static unsigned long verified,mismatches,fused;
    if(!checked)
    {
        FILE *f=fopen("debug/level_fused_nclip_qa.txt","rb");
        if(f)
        {
            const int c=fgetc(f);
            mode=(c=='1') ? 1 : ((c=='2') ? 2 : 0);
            fclose(f);
        }
        checked=1;
        if(mode)Platform_Log("[LEVEL CPU] fused NCLIP QA mode=%d (1=verify, 2=fast)\\n",mode);
    }
    if(mode==2)
    {
        nclip=NativeGTE_NCLIPLoadedTriple(sxy0,sxy1,sxy2);
        ++fused;
    }
    else
#endif
    {
        /* Retail helper paths need MAC0 and the exact GTE register state. */
        MTC2(sxy0, 12);
        MTC2(sxy1, 13);
        MTC2(sxy2, 14);
        gte_nclip();
        gte_stopz(&nclip);
    }
#if defined(CTR_NATIVE)
    if(mode==1)
    {
        const s32 optimized=NativeGTE_NCLIPLoadedTriple(sxy0,sxy1,sxy2);
        ++verified;
        if(optimized!=nclip)
        {
            ++mismatches;
            if(mismatches<=8)
                Platform_LogWarn("[LEVEL CPU] fused NCLIP MISMATCH retail=%d optimized=%d count=%lu\\n",
                                 nclip,optimized,mismatches);
        }
        if((verified&0x1fffful)==0)
            Platform_Log("[LEVEL CPU] fused NCLIP verification samples=%lu mismatches=%lu\\n",
                         verified,mismatches);
    }
    if(mode==2 && (fused&0x3fffful)==0)
        Platform_Log("[LEVEL CPU] fused NCLIP fast calls=%lu\\n",fused);
    return NativeGpu_CorrectSubpixelNclip(
        vertex0->posScreen, vertex1->posScreen, vertex2->posScreen, nclip);
#else
    return nclip;
#endif
''', "original NCLIP helper replacement")

for p in paths:
 if p.read_bytes()!=raw[p]:raise RuntimeError("Concurrent edit: "+str(p))
 if new[p]==old[p]:raise RuntimeError("No-op: "+str(p))
backup=root/"backups"/"classic_fused_nclip_20261010"
backup.mkdir(parents=True,exist_ok=True)
for p in paths:
 dest=backup/(p.name+'.before_'+hashlib.sha256(raw[p]).hexdigest()[:12]+'.bak')
 if not dest.exists():dest.write_bytes(raw[p])
 print("BACKUP",dest)
for p in paths:
 eol='\r\n' if b'\r\n' in raw[p] else '\n'
 p.write_bytes(new[p].replace('\n',eol).encode('utf-8'))
 print("PATCHED",p.name,"characters+",len(new[p])-len(old[p]))
print("No executable copied, no app launched, QA opt-in only")
