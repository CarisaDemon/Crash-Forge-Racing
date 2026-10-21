Crash Forge Racing - Vanilla Racer Separation Tools

The runtime is intentionally fail-safe:
a retail kart is never hidden unless the CURRENT model header / LOD has:
1) a primitive mask,
2) a body_patch.obj,
3) a complete body_patch.bind,
4) a valid selected replacement kart.

Per-header layout:

assets/mods/vanilla_racer_masks/
  crash_<MODEL_HEADER>.mask

assets/mods/vanilla_racer_masks/patches/
  crash/
    <MODEL_HEADER>/
      body_patch.obj
      body_patch.bind
      body_patch.mtl / textures (optional)

WORKFLOW

1. Request a one-shot retail export:
   assets/mods/vanilla_racer_masks/export.txt
   containing:
   crash

2. Run the game once with Crash visible.
   The marker is deleted only after a successful export.
   Debug OBJ files are written under:
   assets/mods/vanilla_racer_masks/debug/

3. Import the exported OBJ into Blender.
   Polygon order is preserved:
   Blender polygon index == CTR primitive index.

   Current exports also include XYZRGB retail vertex colors. The runtime OBJ
   loader understands the same extended vertex format, so automatic patches
   can inherit a useful first-pass color instead of rendering plain white.

4. Select only the original kart faces and run:
   tools/vanilla_racer_separation/export_selected_kart_mask.py

   Rename/output the result to:
   crash_<MODEL_HEADER>.mask

5. Recommended automatic first pass:
   python tools/vanilla_racer_separation/auto_cap_body_patch.py <retail_export.obj> <kart.mask> <body_patch.obj>

   This finds only the interface edges shared by hidden kart faces and visible
   character faces, then closes those holes. It does NOT try to rebuild the
   entire character. That is intentional: the replacement kart should cover
   most of this small cap.

   You can still replace/edit body_patch.obj manually in Blender for a nicer
   back / hips / legs shape. Keep it in the SAME retail local coordinate space.

6. Generate animated bindings:
   python tools/build_vanilla_body_patch.py <retail_export.obj> <body_patch.obj> <body_patch.bind>

7. Validate the complete set before using it:
   python tools/vanilla_racer_separation/validate_patch_set.py <retail_export.obj> <kart.mask> <body_patch.obj> <body_patch.bind>

FAST PATH AFTER THE BLENDER MASK

The helper below performs steps 5-7, copies the mask to the exact per-header
runtime name, and creates the correct patches/<character>/<header>/ folder:

python tools/vanilla_racer_separation/prepare_vanilla_patch.py <retail_export.obj> <kart.mask> --assets-root <game_assets_folder>

Use --body-patch <edited.obj> if you already made a nicer manual patch.

BIND FORMAT

v patchVertex srcA srcB srcC weightA weightB weightC offX offY offZ

- patchVertex is 1-based OBJ vertex index.
- srcA/B/C are retail animated source-vertex indices from the debug export.
- weights are normalized by the runtime/tool.
- offset is stored in CTR local model coordinates.

The body patch follows the original vertex animation; no skeleton conversion is used.

IMPORTANT

Do not make a generic crash.mask for production separation.
Masks and body patches are model-header/LOD specific on purpose.
If a header has not been prepared, Crash simply keeps his original combined kart.
Adventure Mode always keeps the original CTR combinations.
