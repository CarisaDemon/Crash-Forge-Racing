from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
p=root/'platform'/'native_gte_core.c'
bak=root/'backups'/'native_pc_level_20261009'
bak.mkdir(parents=True,exist_ok=True)
original=p.read_bytes()
dest=bak/(p.name+'.original')
if not dest.exists():dest.write_bytes(original)
assert dest.read_bytes()==original
s=original.decode('utf8').replace('\r\n','\n')
assert 'NativeGTE_DivideCached' not in s
anchor='/* Setting bits 12 & 19-22 in FLAG does not set bit 31 */'
assert s.count(anchor)==1
addition=r"""#if defined(CTR_NATIVE)
/* Exact GTE reciprocal LUT for the high-volume level RTPS/RTPT path.
 * CTR often projects thousands of vertices with the same screen distance
 * and recurring 16-bit SZ. Memoize the bit-exact retail divider; when the
 * numerator changes or the 16K-entry low-SZ set collides, recompute exactly.
 * The C2_FLAG saturation remains in Lm_E, after this function.
 * A/B: place debug/gte_division_cache.disable before launch. */
#define NATIVE_GTE_DIV_CACHE_ENTRIES 16384u
struct NativeGTEDivisionCacheEntry
{
	u32 result;
	u16 h;
	u16 sz;
	u8 valid;
};
static struct NativeGTEDivisionCacheEntry
	s_nativeGTEDivisionCache[NATIVE_GTE_DIV_CACHE_ENTRIES];

static u32 NativeGTE_DivideCached(u16 h, u16 sz)
{
	static int checked = 0;
	static int enabled = 1;
	struct NativeGTEDivisionCacheEntry *entry;
	u32 result;

	if (!checked)
	{
		FILE *disableMarker = fopen("debug/gte_division_cache.disable", "rb");
		enabled = disableMarker == NULL;
		if (disableMarker) fclose(disableMarker);
		checked = 1;
	}

	if (!enabled)
		return gte_divide(h, sz);

	entry = &s_nativeGTEDivisionCache[(u32)sz & (NATIVE_GTE_DIV_CACHE_ENTRIES - 1)];
	if (entry->valid && entry->sz == sz && entry->h == h)
		return entry->result;

	result = gte_divide(h, sz);
	entry->result = result;
	entry->h = h;
	entry->sz = sz;
	entry->valid = 1;
	return result;
}
#endif

"""
s=s.replace(anchor,addition+anchor,1)
needle='h_over_sz3 = Lm_E(gte_divide(C2_H, C2_SZ3));'
assert s.count(needle)==1
s=s.replace(needle,
'''#if defined(CTR_NATIVE)
	h_over_sz3 = Lm_E(NativeGTE_DivideCached(C2_H, C2_SZ3));
#else
	h_over_sz3 = Lm_E(gte_divide(C2_H, C2_SZ3));
#endif''')
p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('BACKUP',dest,'SHA256',hashlib.sha256(original).hexdigest())
print('SOURCE',p,'SHA256',hashlib.sha256(p.read_bytes()).hexdigest())
print('EXACT_GTE_DIV_CACHE_INSERTED')
