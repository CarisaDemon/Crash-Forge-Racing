from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
p=root/'platform'/'native_gte_core.c'
backup=root/'backups'/'gte_compact_tables_20261009'
backup.mkdir(parents=True, exist_ok=True)
raw=p.read_bytes()
b=backup/'native_gte_core.c.original'
if not b.exists():b.write_bytes(raw)
assert b.read_bytes()==raw,'Source was changed; abort.'
s=raw.decode('utf8').replace('\r\n','\n')
def replace_once(old,new):
    global s
    assert s.count(old)==1,(old,s.count(old))
    s=s.replace(old,new,1)
replace_once('#define NATIVE_GTE_SUBPIXEL_BUCKETS (1u << 16)',
             '#define NATIVE_GTE_SUBPIXEL_BUCKETS (1u << 13) /* L3-local, collision audit */')
replace_once('#define NATIVE_GTE_SUBPIXEL_VALUE_BUCKETS (1u << 16)',
             '#define NATIVE_GTE_SUBPIXEL_VALUE_BUCKETS (1u << 13) /* L3-local, collision audit */')
replace_once('global_variable u32 s_nativeGTESubpixelGeneration = 1;',
'''global_variable u32 s_nativeGTESubpixelGeneration = 1;
global_variable u64 s_nativeGTEAddressEvictions = 0;
global_variable u64 s_nativeGTEValueEvictions = 0;''')
replace_once('''\ts_nativeGTESubpixelGeneration++;
\tif (s_nativeGTESubpixelGeneration == 0)''',
'''\ts_nativeGTESubpixelGeneration++;
\tif ((s_nativeGTESubpixelGeneration % 2000u) == 0)
\t{
\t\tPlatform_Log("[GTE COMPACT] mapAddressBytes=%u mapValueBytes=%u evictedAddress=%llu evictedValue=%llu last2000frames\\n",
\t\t\t(unsigned)sizeof(s_nativeGTESubpixelMap),
\t\t\t(unsigned)sizeof(s_nativeGTESubpixelValueMap),
\t\t\t(unsigned long long)s_nativeGTEAddressEvictions,
\t\t\t(unsigned long long)s_nativeGTEValueEvictions);
\t\ts_nativeGTEAddressEvictions = 0;
\t\ts_nativeGTEValueEvictions = 0;
\t}
\tif (s_nativeGTESubpixelGeneration == 0)''')
replace_once('''\tif (entry == NULL)
\t{
\t\tentry = &s_nativeGTESubpixelValueMap[base + ((packedSxy >> 5) & (NATIVE_GTE_SUBPIXEL_VALUE_WAYS - 1))];
\t\tentry->generation = 0;
\t}''',
'''\tif (entry == NULL)
\t{
\t\ts_nativeGTEValueEvictions++;
\t\tentry = &s_nativeGTESubpixelValueMap[base + ((packedSxy >> 5) & (NATIVE_GTE_SUBPIXEL_VALUE_WAYS - 1))];
\t\tentry->generation = 0;
\t}''')
replace_once('''\t\tif (entry == NULL)
\t\t{
\t\t\t// Extremely rare 5th collision in one bucket: deterministically replace''',
'''\t\tif (entry == NULL)
\t\t{
\t\t\ts_nativeGTEAddressEvictions++;
\t\t\t// Extremely rare 5th collision in one bucket: deterministically replace''')
p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('PATCH_OK',p)
print('BACKUP',b,'SHA256',hashlib.sha256(raw).hexdigest())
print('NEW_HASH',hashlib.sha256(p.read_bytes()).hexdigest())
print('COMPACT_MAP_BITS=13, original=16, collision counters every 2000 frames.')
