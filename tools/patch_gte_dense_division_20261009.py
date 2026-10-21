from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
p=root/'platform'/'native_gte_core.c'
backup=root/'backups'/'native_dense_division_20261009'
backup.mkdir(parents=True,exist_ok=True)
raw=p.read_bytes()
orig=backup/'native_gte_core.c.original'
if not orig.exists():orig.write_bytes(raw)
assert raw==orig.read_bytes(), 'Concurrent source edit: abort'
s=raw.decode('utf-8').replace('\r\n','\n')
anchor='''static struct NativeGTEDivisionCacheEntry
	s_nativeGTEDivisionCache[NATIVE_GTE_DIV_CACHE_ENTRIES];

static u32 NativeGTE_DivideCached(u16 h, u16 sz)'''
add='''static struct NativeGTEDivisionCacheEntry
	s_nativeGTEDivisionCache[NATIVE_GTE_DIV_CACHE_ENTRIES];

/* A/B candidate: exact 16-bit direct-index GTE reciprocal cache.
 * No hash collisions; 512 KiB resident table, indexed by depth.
 * Does not alter any PS1 flags, saturation or reciprocal bits.
 * Enable only if debug/gte_dense_cache.enable exists at launch.
 * Leaving the marker absent gives the exact previous path. */
struct NativeGTEDenseDivisionEntry
{
	u32 result;
	u16 h;
	u8 valid;
};
static struct NativeGTEDenseDivisionEntry
	s_nativeGTEDenseDivisionCache[65536];
static int s_nativeGTEDenseChecked;
static int s_nativeGTEDenseEnabled;

static u32 NativeGTE_DivideCached(u16 h, u16 sz)'''
assert s.count(anchor)==1
s=s.replace(anchor,add,1)
needle='''	if (!checked)
	{
		FILE *disableMarker = fopen("debug/gte_division_cache.disable", "rb");'''
replacement='''	if (!s_nativeGTEDenseChecked)
	{
		FILE *marker = fopen("debug/gte_dense_cache.enable", "rb");
		s_nativeGTEDenseEnabled = marker != NULL;
		if (marker) fclose(marker);
		s_nativeGTEDenseChecked = 1;
	}
	if (s_nativeGTEDenseEnabled)
	{
		struct NativeGTEDenseDivisionEntry *dense =
			&s_nativeGTEDenseDivisionCache[sz];
		if (dense->valid && dense->h == h)
			return dense->result;
		result = gte_divide(h, sz);
		dense->result = result;
		dense->h = h;
		dense->valid = 1;
		return result;
	}

	if (!checked)
	{
		FILE *disableMarker = fopen("debug/gte_division_cache.disable", "rb");'''
assert s.count(needle)==1
s=s.replace(needle,replacement,1)
p.write_bytes(s.replace('\n','\r\n').encode('utf-8'))
print('BACKUP',orig,'SHA256',hashlib.sha256(raw).hexdigest())
print('CHANGED',p,'SHA256',hashlib.sha256(p.read_bytes()).hexdigest())
print('BENCH_SWITCH debug/gte_dense_cache.enable (default OFF)')
