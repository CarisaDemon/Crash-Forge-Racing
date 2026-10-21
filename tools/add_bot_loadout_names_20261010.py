"""Print fully resolved bot loadout per spawn/race with exact IDs, names, color.
Runs only at initialization, never per render frame.
"""
from pathlib import Path
import hashlib
root=Path(r"C:\Crash Team Racing\CTR v2.0.0 Source")
p=root/"game"/"BOTS.c"
raw=p.read_bytes()
nl="\r\n" if b"\r\n" in raw else "\n"
s=raw.decode("utf-8").replace("\r\n","\n")
old='''static u32 s_nativeBotLoadoutRng;

static u32 BOTS_NativeLoadoutRandom(void)
'''
new='''static u32 s_nativeBotLoadoutRng;

/* Log the RESOLVED loadout used by this bot, not only the random pick's
 * requested ID. Bots can inherit original kart/wheels or retail fallbacks. */
static void BOTS_NativeLogResolvedLoadout(int driverID, const char *reason)
{
    const int character=RacerLoadout_GetCharacter(driverID);
    const int kart=RacerLoadout_GetEffectiveKart(driverID);
    const int wheels=RacerLoadout_GetEffectiveWheels(driverID);
    const int color=RacerLoadout_GetKartColor(driverID);
    const char *charName=CharacterRegistry_GetDisplayName(character);
    const char *kartName=VehiclePartRegistry_GetDisplayName(VEHICLE_PART_KART,kart);
    const char *wheelName=VehiclePartRegistry_GetDisplayName(VEHICLE_PART_WHEELS,wheels);
    Platform_Log(
        "[BOT LOADOUT] reason=%s bot=%d character=%d(%s) kart=%d(%s) wheels=%d(%s) color=%d\\\\n",
        reason ? reason : "race",driverID,character,
        charName?charName:"retail/unknown",kart,
        kartName?kartName:"original/inherited",wheels,
        wheelName?wheelName:"original/inherited",color);
}

static u32 BOTS_NativeLoadoutRandom(void)
'''
if s.count(old)!=1:raise RuntimeError("anchor botLog function")
s=s.replace(old,new,1)
old1='''\t\tdriverID, characterID, kartID, wheelID, modCount);
}
'''
new1='''\t\tdriverID, characterID, kartID, wheelID, modCount);
    BOTS_NativeLogResolvedLoadout(driverID,"normal");
}
'''
if s.count(old1)!=1:raise RuntimeError("normal bot loadout log anchor")
s=s.replace(old1,new1,1)
old2='''\t\tdriverID, customID, kartID, wheelID);
}
#endif
'''
new2='''\t\tdriverID, customID, kartID, wheelID);
    BOTS_NativeLogResolvedLoadout(driverID,"stress");
}
#endif
'''
if s.count(old2)!=1:raise RuntimeError("stress bot log anchor")
s=s.replace(old2,new2,1)
# Ensure C string literal uses backslash-n escape and not a literal backslash backslash n.
s=s.replace('color=%d\\\\\\\\n",','color=%d\\\\n",')
if p.read_bytes()!=raw:raise RuntimeError("Concurrent edit")
dir=root/"backups"/"bot_loadout_names_20261010"
dir.mkdir(parents=True,exist_ok=True)
bak=dir/(p.name+".before_"+hashlib.sha256(raw).hexdigest()[:12]+".bak")
if not bak.exists():bak.write_bytes(raw)
p.write_bytes(s.replace("\n",nl).encode("utf-8"))
print("BACKUP",bak)
print("UPDATED names & kart color for every spawned bot, all races")
