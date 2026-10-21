CRASH FORGE - MANUAL VEHICLE MOD PACKS

This folder defines the canonical manual format that the future builder must generate.

KART
  assets/mods/karts/<slug>/
    kart.ini
    <asset_name>.obj
    <asset_name>.mtl
    textures...

WHEELS
  assets/mods/wheels/<slug>/
    wheels.ini
    <asset_name>.obj
    <asset_name>.mtl
    textures...

KART RESPONSIBILITIES
- kart body mesh
- driver seat offset
- 4 wheel mount positions
- exhaust positions
- exhaust rotations for smoke + turbo fire

WHEEL PACK RESPONSIBILITIES
- appearance/geometry of the wheels
- model scale/offset
- four wheel object/group names:
    wheel_fl
    wheel_fr
    wheel_rl
    wheel_rr
- wheel placement is NOT stored in wheels.ini; it belongs to the selected kart

CANONICAL CONFIG NAMES
- use [kart] for kart.ini
- use [wheels] for wheels.ini
- use asset_name under [model]
- use [attachments] for seat/wheels/exhaust
- use exhaust_*_rotation_x/y/z in degrees (not direction vectors)

MANUAL WORKFLOW
1. Put the exported OBJ/MTL/textures together in one source folder.
2. Create the matching INI from the templates in this directory.
3. Run validate_vehicle_mod.py on the folder.
4. Copy the validated folder to assets/mods/karts or assets/mods/wheels.
5. Tune model scale/offset, kart wheel mounts, seat and exhaust attachments.
6. Only after the manual path is validated should Crash Forge's builder UI be updated.

The validator does not compile or modify the game.
