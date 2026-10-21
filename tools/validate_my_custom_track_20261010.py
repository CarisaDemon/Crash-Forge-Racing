"""Pure read-only verification of mod files against Crash Forge's native_custom_tracks.c."""
from pathlib import Path
import struct,configparser,hashlib
root=Path(r"C:\Crash Team Racing\Crash Team Racing Compiled Custom Music\assets\mods\tracks\my_custom_track")
ini=configparser.ConfigParser(interpolation=None)
ini.read(root/"track.ini",encoding="utf-8")
assert ini["track"]["enabled"].lower() in ("true","1")
assert ini["track"]["format"].lower()=="native_lev_vrm"
kind_files=[("LEV",root/ini["track"]["lev"],1),("VRM",root/ini["track"]["vrm"],2)]
def u32(data,pos):
    assert pos>=0 and pos+4<=len(data),f"pointer offset out of bounds: {pos}"
    return struct.unpack_from("<I",data,pos)[0]
for name,path,kind in kind_files:
    assert path.is_file()
    b=path.read_bytes()
    expected=ini["checksums"][("lev" if kind==1 else "vrm")+"_sha256"]
    actual=hashlib.sha256(b).hexdigest()
    assert actual==expected,(name,"hash mismatch")
    if kind==1:
        assert len(b)>=32
        mapoff=u32(b,0)
        assert 32<=mapoff<=len(b)-12,("map offset",mapoff,len(b))
        sz=u32(b,mapoff+4)
        assert sz>=4 and sz%4==0 and sz<=len(b)-mapoff-8,("pointer bytes",sz)
        relocation_count=0
        for pos in range(mapoff+8,mapoff+8+sz,4):
            value=u32(b,pos);off=value & ~3
            assert off<=mapoff-4,("bad LEV relocation",hex(off))
            target=u32(b,4+off)
            assert target==0 or target<=mapoff,("LEV target points out of bounds",hex(target))
            relocation_count+=1
        print("LEV_VALID",name,"bytes",len(b),"relocation_count",relocation_count,"ptr_map",mapoff)
    else:
        assert len(b)>=24 and u32(b,0)==0x20
        cursor=4
        blocks=0
        while blocks<2048:
            value=u32(b,cursor)
            if value==0:
                assert cursor+4==len(b) and blocks>0,("VRM terminator",cursor,len(b))
                break
            assert 12<=value<=len(b)-(cursor+4),("VRM segment",blocks,value)
            cursor+=value+4
            blocks+=1
        else: raise AssertionError("VRM 2048 segment limit")
        print("VRM_VALID",name,"bytes",len(b),"blocks",blocks)
print("META",dict(ini["track"]))
print("MOD_PACKAGE_VALID all native file checks passed; game compatibility and actual rendering not yet confirmed.")
