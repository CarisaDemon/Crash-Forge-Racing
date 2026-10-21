"""Install the native CNK 3D HUD resources in a Crash Forge game build.

Called when preparing a QA or public game directory. The HUD expects PNGs in
<game>/assets/UI_NATIVE; copying only the EXE will force the CNK 2D fallback.
Usage: python tools/install_native_hud_assets.py "C:/Path/To/Crash Forge Racing"
"""
from pathlib import Path
import argparse
import hashlib
import shutil
import struct

ASSETS = ("cnk3d_body_v2.png", "cnk3d_needle_v2.png")
SOURCE = Path(__file__).resolve().parents[1] / "assets" / "UI_NATIVE"


def validate_png(path: Path) -> None:
    with path.open("rb") as stream:
        header = stream.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError(f"Invalid PNG: {path}")
    width, height = struct.unpack(">II", header[16:24])
    if (width, height) != (256, 256):
        raise ValueError(f"CNK 3D texture must be 256x256: {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game_dir", type=Path)
    args = parser.parse_args()
    game = args.game_dir.resolve()
    if not game.is_dir() or not (game / "assets").is_dir():
        parser.error(f"Not a game folder with assets/: {game}")
    destination = game / "assets" / "UI_NATIVE"
    destination.mkdir(parents=True, exist_ok=True)
    for filename in ASSETS:
        src, dst = SOURCE / filename, destination / filename
        validate_png(src)
        shutil.copy2(src, dst)
        validate_png(dst)
        assert hashlib.sha256(src.read_bytes()).digest() == hashlib.sha256(dst.read_bytes()).digest()
        print(f"OK: {dst}")
    print("CNK 3D HUD assets installed. CNK 2D assets and HUD settings unchanged.")


if __name__ == "__main__":
    main()
