"""Add conservative test-only early offscreen exit in recursive ground/direct preflight."""
from pathlib import Path
import hashlib,shutil
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
file=root/'game/226/226_00_DrawLevelOvr1P.c'
original=file.read_bytes()
oldsha=hashlib.sha256(original).hexdigest()
assert oldsha=='dd46dcca61c48198f1f16bdde267afa0e1a44136a9b7f7b0e4ed2d1af5c8ecf4', 'Unrecognized source SHA; concurrent edit '+oldsha
assert b'DrawLevelOvr1P_EarlyOffscreenQaEnabled' not in original
eol=b'\r\n' if b'\r\n' in original else b'\n'
def enc(s):return s.encode('ascii').replace(b'\n',eol)
a=enc('static int Ovr226_800a3b90_SelectAndStoreGround4x1DirectMask(')
b=enc('static int Ovr226_800a3b90_Ground4x1DirectPreflight(')
first=original.find(a)
last=original.find(b,first)
assert first>=0 and last>first
region=original[first:last]
assert region.count(enc('s32 primaryNclip = DrawLevelOvr1P_NclipProjected(projected, primaryIndices);'))==1
assert region.count(enc('''	if (DrawLevelOvr1P_IsProjectedFaceOffscreen(NULL, projected, indices))
	{
		return 0;
	}'''))==1
helper=enc(r'''#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
/* Experimental only. Retail sets GTE MAC/FLAG before offscreen check,
 * so DO NOT ship until the difference in COP2 side-effects is proven safe. */
static int DrawLevelOvr1P_EarlyOffscreenQaEnabled(void)
{
    static int checked,enabled;
    if(!checked)
    {
        FILE *f=fopen("debug/level_early_offscreen_nclip_qa.enable","rb");
        enabled=(f!=NULL);
        if(f)fclose(f);
        checked=1;
        if(enabled)Platform_Log("[EARLY OFFSCREEN QA] try skip two GTE NCLIP when packed face fully offscreen\n");
    }
    return enabled && NativePerf_IsStressTestMeasuring();
}
#endif

''')
old=enc('''	DrawLevelOvr1P_Scratch()->directMask = allowedMask;

	s32 primaryNclip = DrawLevelOvr1P_NclipProjected(projected, primaryIndices);''')
new=enc('''	DrawLevelOvr1P_Scratch()->directMask = allowedMask;
#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
	const int earlyQa=DrawLevelOvr1P_EarlyOffscreenQaEnabled();
	if(earlyQa)
	{
		static u32 qaFaces,qaOffscreen;
		const int offscreen=DrawLevelOvr1P_IsProjectedFaceOffscreen(NULL, projected, indices);
		++qaFaces;
		qaOffscreen+=(u32)offscreen;
		if(qaFaces>=100000u)
		{
			Platform_Log("[EARLY OFFSCREEN QA] faces=%u earlyCulled=%u\\n",qaFaces,qaOffscreen);
			qaFaces=0;qaOffscreen=0;
		}
		if(offscreen)return 0;
	}
#endif
	s32 primaryNclip = DrawLevelOvr1P_NclipProjected(projected, primaryIndices);''')
assert region.count(old)==1
region=region.replace(old,new,1)
offscreenOld=enc('''	if (DrawLevelOvr1P_IsProjectedFaceOffscreen(NULL, projected, indices))
	{
		return 0;
	}''')
offscreenNew=enc('''#if defined(CTR_NATIVE) && defined(CTR_INTERNAL)
	if (!earlyQa && DrawLevelOvr1P_IsProjectedFaceOffscreen(NULL, projected, indices))
#else
	if (DrawLevelOvr1P_IsProjectedFaceOffscreen(NULL, projected, indices))
#endif
	{
		return 0;
	}''')
assert region.count(offscreenOld)==1
region=region.replace(offscreenOld,offscreenNew,1)
patched=original[:first]+helper+region+original[last:]
assert patched!=original and patched.count(b'DrawLevelOvr1P_EarlyOffscreenQaEnabled')==2
bk=root/'backups'/'early_offscreen_nclip_20261009'
bk.mkdir(parents=True,exist_ok=True)
backup=bk/'226_00_DrawLevelOvr1P.c.before'
assert not backup.exists()
shutil.copy2(file,backup)
assert backup.read_bytes()==original
file.write_bytes(patched)
print('EARLY_OFFSCREEN_EXPERIMENT_PATCHED','OLD',oldsha,'NEW',hashlib.sha256(patched).hexdigest(),'BACKUP',backup,flush=True)
