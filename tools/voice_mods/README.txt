CRASH FORGE - CUSTOM VOICE PACKS
================================

STATUS
------
The game does NOT load custom WAV voices yet.

Current behavior:
- custom character IDs are detected by Voiceline_RequestPlay;
- the ID is converted to CharacterRegistry_GetDriverPackID;
- fallback_retail from character.ini supplies the retail voice;
- this prevents dynamic roster IDs from indexing retail voice tables.

The folder voice_template_complete defines the target format for the future
custom voice backend. It is intentionally safe to keep in tools/ today.

TARGET LOCATION
---------------
Runtime packs should eventually live at:
  assets/mods/voices/<voice_slug>/voice.ini

A racer should reference one with:
  voice = <voice_slug>

That character.ini key is NOT parsed by the current build yet.
COMPLETE PACK
-------------
A complete pack contains 21 WAV slots:

2 immediate short reactions:
- short_reaction_1.wav
- short_reaction_2.wav

19 named retail-style lines:
- active_taunt_1 / active_taunt_2
- big_air_1 / big_air_2
- finish_1 / finish_2 / finish_3
- laugh_taunt_1 / laugh_taunt_2
- ouch_1 / ouch_2
- passive_taunt_1 / passive_taunt_2
- sneaky_taunt_1 / sneaky_taunt_2
- spinout_1 / spinout_2
- yay_1 / yay_2

The 19 names come from the voice list preserved in namespace_Howl.h.
The 2 short reactions represent the current immediate voiceType 0/1 path.
RECOMMENDED WAV FORMAT
----------------------
- PCM WAV
- 16-bit signed
- mono
- 44100 Hz
- trimmed leading/trailing silence
- avoid clipping
- keep reactions short

The native mixer outputs at 44100 Hz, so this format avoids needless
resampling in the first implementation.

The template WAVs are 0.25-second SILENT placeholders only.
Replace them with real recordings before using the pack.

FALLBACK
--------
missing_policy = retail_fallback is recommended.

If a custom clip is absent or invalid:
- use fallback_retail for that event;
- never mute the character by accident;
- never crash because one file is missing.
IMPLEMENTATION NOTES
--------------------
Do not decode a WAV from disk every time a line triggers.
Preload/cache selected racers' voice packs before gameplay.

Keep CTR's existing queue/cooldown/random behavior where possible.

Important:
- retail timeSet1[16] and timeSet2[16] cannot index dynamic character IDs;
- custom characters need native sidecar cooldown/played-state data;
- the retail fallback path can continue using the original arrays.

Custom voices should use the same logical exclusive voice/XA channel,
so they do not overlap uncontrollably with retail speech.

Android should consume the same voice.ini and WAV assets.
Do not make the pack format Windows-specific.
