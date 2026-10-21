from pathlib import Path
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
game=root/'game'/'226'/'226_00_DrawLevelOvr1P.c'
gte=root/'platform'/'native_gte_core.c'
s=game.read_bytes().decode('utf8').replace('\r\n','\n')
old='''#include <common.h>
#if defined(CTR_NATIVE)
s32 NativeGpu_CorrectSubpixelNclip'''
new='''#include <common.h>
#if defined(CTR_NATIVE)
#include <platform/native_renderer.h>
void NativeGTE_GetLevelPCView(s16 outM[3][3], s32 outT[3], int *screen, int *wide);
s32 NativeGpu_CorrectSubpixelNclip'''
assert s.count(old)==1
s=s.replace(old,new)
old='''	if (NativeRenderer_LevelPCEnabled())
	{
		const s16 viewM[3][3] = {
			{(s16)C2_R11, (s16)C2_R12, (s16)C2_R13},
			{(s16)C2_R21, (s16)C2_R22, (s16)C2_R23},
			{(s16)C2_R31, (s16)C2_R32, (s16)C2_R33}
		};
		const s32 viewT[3] = {(s32)C2_TRX, (s32)C2_TRY, (s32)C2_TRZ};
		NativeRenderer_LevelPCBeginFrame(
			mesh->ptrQuadBlockArray, viewM, viewT,
			pb->distanceToScreen_PREV,
			activeDispEnv.disp.w, activeDispEnv.disp.h,
			NativeGTE_GetWideModeCached());
	}'''
new='''	if (NativeRenderer_LevelPCEnabled())
	{
		s16 viewM[3][3];
		s32 viewT[3];
		int nativeScreen = 0;
		int nativeWide = 0;
		NativeGTE_GetLevelPCView(viewM, viewT, &nativeScreen, &nativeWide);
		/* CTR's 1P logical projection is 320x240; the host viewport may be
		 * widescreen, but the presentation mapper handles host pixels. */
		NativeRenderer_LevelPCBeginFrame(
			mesh->ptrQuadBlockArray, viewM, viewT,
			nativeScreen, 320, 240, nativeWide);
	}'''
assert s.count(old)==1
s=s.replace(old,new)
game.write_bytes(s.replace('\n','\r\n').encode('utf8'))

g=gte.read_bytes().decode('utf8').replace('\r\n','\n')
assert 'void NativeGTE_GetLevelPCView(' not in g
g+='''
#if defined(CTR_NATIVE)
/* Read-only camera snapshot for the experimental resident-PC world renderer.
 * The native static-world preview is drawn after retail OT processing, but
 * its matrices must be captured at the level's own GTE projection phase. */
void NativeGTE_GetLevelPCView(s16 outM[3][3], s32 outT[3], int *screen, int *wide)
{
	if (outM != NULL)
	{
		outM[0][0] = (s16)C2_R11; outM[0][1] = (s16)C2_R12; outM[0][2] = (s16)C2_R13;
		outM[1][0] = (s16)C2_R21; outM[1][1] = (s16)C2_R22; outM[1][2] = (s16)C2_R23;
		outM[2][0] = (s16)C2_R31; outM[2][1] = (s16)C2_R32; outM[2][2] = (s16)C2_R33;
	}
	if (outT != NULL)
	{
		outT[0] = (s32)C2_TRX;
		outT[1] = (s32)C2_TRY;
		outT[2] = (s32)C2_TRZ;
	}
	if (screen != NULL) *screen = (int)C2_H;
	if (wide != NULL) *wide = NativeGTE_GetWideModeCached();
}
#endif
'''
gte.write_bytes(g.replace('\n','\r\n').encode('utf8'))
print('REPAIRED_UNITY_DECLARATIONS_AND_CAMERA_ACCESSOR')
