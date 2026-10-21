#!/usr/bin/env python3
import configparser
import math
import pathlib
import re
import sys

WHEEL_NAMES = ("wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr")
MAX_EXHAUSTS = 4


def fail(msg, errors):
    print("[FAIL] " + msg)
    errors.append(msg)


def warn(msg):
    print("[WARN] " + msg)


def ok(msg):
    print("[OK]   " + msg)


def finite_float(cfg, section, key, errors, required=False):
    if not cfg.has_option(section, key):
        if required:
            fail(f"missing [{section}] {key}", errors)
        return None
    raw = cfg.get(section, key)
    try:
        value = float(raw)
    except ValueError:
        fail(f"[{section}] {key} is not numeric: {raw}", errors)
        return None
    if not math.isfinite(value):
        fail(f"[{section}] {key} is not finite", errors)
        return None
    return value


def read_config(path, errors):
    cfg = configparser.ConfigParser(
        interpolation=None,
        strict=True,
        inline_comment_prefixes=(";", "#"),
    )
    cfg.optionxform = str.lower
    try:
        with path.open("r", encoding="utf-8-sig") as f:
            cfg.read_file(f)
    except (OSError, configparser.Error) as e:
        fail(f"cannot parse {path.name}: {e}", errors)
        return None
    return cfg


def pick_obj(folder, asset_name, errors):
    objs = list(folder.glob("*.obj"))
    preferred = folder / f"{asset_name}.obj"
    generic = folder / "model.obj"

    if preferred.exists():
        return preferred
    if generic.exists():
        return generic
    if len(objs) == 1:
        return objs[0]

    if not objs:
        fail("no OBJ found in pack folder", errors)
    else:
        fail(
            "ambiguous OBJ folder; use <asset_name>.obj or model.obj",
            errors,
        )
    return None


def parse_obj(obj, errors):
    groups = set()
    mtllibs = []
    try:
        for raw in obj.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            s = raw.strip()
            if s.startswith("o ") or s.startswith("g "):
                name = s[2:].strip()
                if name:
                    groups.add(name)
            elif s.startswith("mtllib "):
                name = s[7:].strip()
                if name:
                    mtllibs.append(name)
    except OSError as e:
        fail(f"cannot read OBJ: {e}", errors)
    return groups, mtllibs


def validate_mtl_and_textures(folder, mtllibs, errors):
    if not mtllibs:
        warn("OBJ has no mtllib; vertex-color-only assets can still be valid")
        return

    for mtl_name in mtllibs:
        mtl = folder / pathlib.Path(mtl_name).name
        if not mtl.exists():
            fail(f"missing MTL referenced by OBJ: {mtl.name}", errors)
            continue
        ok(f"MTL found: {mtl.name}")
        try:
            lines = mtl.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        except OSError as e:
            fail(f"cannot read MTL {mtl.name}: {e}", errors)
            continue

        for raw in lines:
            s = raw.strip()
            if not s.lower().startswith("map_kd "):
                continue
            tex_name = s[7:].strip().strip('"')
            tex = folder / pathlib.Path(tex_name).name
            if not tex.exists():
                fail(f"missing texture referenced by {mtl.name}: {tex.name}", errors)
            else:
                ok(f"texture found: {tex.name}")


def validate_model(cfg, folder, errors):
    if not cfg.has_section("model"):
        fail("missing [model] section", errors)
        return None

    asset_name = cfg.get("model", "asset_name", fallback="").strip()
    if not asset_name:
        asset_name = cfg.get("model", "asset", fallback="").strip()
    if not asset_name:
        fail("missing [model] asset_name", errors)
        return None
    if len(asset_name) >= 64:
        fail("asset_name must be shorter than 64 characters", errors)

    scale = finite_float(cfg, "model", "scale", errors)
    if scale is not None and not (0.001 < scale < 100.0):
        fail("[model] scale must be > 0.001 and < 100", errors)

    for key in ("offset_x", "offset_y", "offset_z"):
        finite_float(cfg, "model", key, errors)

    obj = pick_obj(folder, asset_name, errors)
    if obj:
        ok(f"OBJ selected: {obj.name}")
    return obj


def validate_triplet(cfg, section, prefix, errors, optional=True):
    keys = [f"{prefix}_{axis}" for axis in "xyz"]
    present = [cfg.has_option(section, k) for k in keys]
    if not any(present):
        return False
    if not all(present):
        fail(f"{prefix} must provide x/y/z together", errors)
        return False
    for key in keys:
        finite_float(cfg, section, key, errors, required=True)
    return True


def validate_kart(cfg, folder, obj, errors):
    if not cfg.has_section("kart"):
        fail("kart.ini must contain [kart]", errors)
    name = cfg.get("kart", "name", fallback="").strip() if cfg.has_section("kart") else ""
    if not name:
        fail("missing [kart] name", errors)

    if not cfg.has_section("attachments"):
        warn("no [attachments]; retail seat/wheel/exhaust fallback will be used")
        return

    validate_triplet(cfg, "attachments", "seat", errors)

    for wheel in WHEEL_NAMES:
        validate_triplet(cfg, "attachments", wheel, errors)

    if cfg.has_option("attachments", "exhaust_count"):
        raw = cfg.get("attachments", "exhaust_count").strip()
        try:
            count = int(raw, 10)
        except ValueError:
            fail("exhaust_count must be an integer 0..4", errors)
            count = -1

        if not (0 <= count <= MAX_EXHAUSTS):
            fail("exhaust_count must be between 0 and 4", errors)
        else:
            ok(f"exhaust_count = {count}")
            for i in range(count):
                validate_triplet(
                    cfg, "attachments", f"exhaust_{i}", errors, optional=False
                )
                for axis in "xyz":
                    key = f"exhaust_{i}_rotation_{axis}"
                    finite_float(cfg, "attachments", key, errors)

            for i in range(count, MAX_EXHAUSTS):
                prefix = f"exhaust_{i}_"
                if any(k.startswith(prefix) for k, _ in cfg.items("attachments")):
                    warn(
                        f"exhaust_{i} values exist but exhaust_count={count}; "
                        "runtime will ignore that mount"
                    )


def validate_wheels(cfg, folder, obj, errors):
    section = "wheels" if cfg.has_section("wheels") else "wheel"
    if not cfg.has_section(section):
        fail("wheels.ini must contain [wheels] (legacy [wheel] is also accepted)", errors)
        return

    name = cfg.get(section, "name", fallback="").strip()
    if not name:
        fail(f"missing [{section}] name", errors)

    if obj is None:
        return

    groups, _ = parse_obj(obj, errors)
    missing = [name for name in WHEEL_NAMES if name not in groups]
    if missing:
        fail("wheel OBJ is missing groups/objects: " + ", ".join(missing), errors)
    else:
        ok("wheel groups found: " + ", ".join(WHEEL_NAMES))


def main():
    if len(sys.argv) != 2:
        print("Usage: validate_vehicle_mod.py <kart-or-wheels-folder>")
        return 2

    folder = pathlib.Path(sys.argv[1]).resolve()
    errors = []

    if not folder.is_dir():
        fail(f"folder does not exist: {folder}", errors)
        return 1

    kart_ini = folder / "kart.ini"
    wheels_ini = folder / "wheels.ini"

    if kart_ini.exists() and wheels_ini.exists():
        fail("folder cannot contain both kart.ini and wheels.ini", errors)
        return 1
    if kart_ini.exists():
        kind = "kart"
        ini = kart_ini
    elif wheels_ini.exists():
        kind = "wheels"
        ini = wheels_ini
    else:
        fail("folder must contain kart.ini or wheels.ini", errors)
        return 1

    print(f"Crash Forge manual {kind} validation")
    print(f"Folder: {folder}")

    cfg = read_config(ini, errors)
    if cfg is None:
        return 1

    obj = validate_model(cfg, folder, errors)

    groups = set()
    mtllibs = []
    if obj is not None:
        groups, mtllibs = parse_obj(obj, errors)
        validate_mtl_and_textures(folder, mtllibs, errors)

    if kind == "kart":
        validate_kart(cfg, folder, obj, errors)
    else:
        validate_wheels(cfg, folder, obj, errors)

    unknown_sections = [
        s for s in cfg.sections()
        if s.lower() not in {"kart", "wheel", "wheels", "model", "attachments", "seat", "exhaust", "assets"}
    ]
    if unknown_sections:
        warn("unknown sections ignored by runtime: " + ", ".join(unknown_sections))

    print("")
    if errors:
        print(f"INVALID: {len(errors)} error(s)")
        return 1

    print("VALID")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
