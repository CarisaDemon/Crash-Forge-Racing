# Win64 build (CTR_WIN64): clear IMAGE_FILE_LARGE_ADDRESS_AWARE and HIGH_ENTROPY_VA so Windows keeps the
# whole process below 2 GB, which the 4-byte P32 pointers in PS1-layout structs rely on.
import struct, sys

path = sys.argv[1]
data = bytearray(open(path, "rb").read())
pe = struct.unpack_from("<I", data, 0x3C)[0]
if data[pe:pe + 4] != b"PE\0\0" or struct.unpack_from("<H", data, pe + 4)[0] != 0x8664:
    sys.exit("pe_clear_laa: not a x64 PE: " + path)
characteristics = pe + 4 + 18
dll_characteristics = pe + 24 + 70
struct.pack_into("<H", data, characteristics, struct.unpack_from("<H", data, characteristics)[0] & ~0x0020)
struct.pack_into("<H", data, dll_characteristics, struct.unpack_from("<H", data, dll_characteristics)[0] & ~0x0020)
open(path, "wb").write(bytes(data))
print("pe_clear_laa: LARGEADDRESSAWARE and HIGH_ENTROPY_VA cleared on " + path)
