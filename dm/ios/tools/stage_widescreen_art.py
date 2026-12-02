#!/usr/bin/env python3
"""Stage the optional widescreen side artwork into the generated app resources."""
import argparse
from pathlib import Path
import shutil
import struct


ASSET_NAMES = (
    "main-menu-left.png",
    "main-menu-right.png",
    "character-select-left.png",
    "character-select-right.png",
)
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
EXPECTED_SIZE = (210, 1080)


# Check the PNG header and dimensions before staging any of the four panels.
def ValidateAssets(sourceDirectory):
    ASSETS = []
    for NAME in ASSET_NAMES:
        PATH = sourceDirectory / NAME
        if not PATH.is_file():
            raise ValueError(f"Missing widescreen artwork: {PATH}")
        with PATH.open("rb") as IMAGE:
            HEADER = IMAGE.read(24)
        if (len(HEADER) != 24 or HEADER[:8] != PNG_SIGNATURE or
                HEADER[8:12] != struct.pack(">I", 13) or HEADER[12:16] != b"IHDR"):
            raise ValueError(f"Not a PNG image: {PATH}")
        SIZE = struct.unpack(">II", HEADER[16:24])
        if SIZE != EXPECTED_SIZE:
            raise ValueError(f"Unexpected artwork size {SIZE} for {PATH}; expected {EXPECTED_SIZE}")
        ASSETS.append(PATH)
    return ASSETS


# Copy only the named artwork into a fresh generated-resource directory.
def StageAssets(sourceDirectory, destinationDirectory):
    ASSETS = ValidateAssets(sourceDirectory)
    destinationDirectory.mkdir(parents=True, exist_ok=False)
    for ASSET in ASSETS:
        shutil.copyfile(ASSET, destinationDirectory / ASSET.name)


# Accept external source and generated destination paths at build time.
def Main():
    PARSER = argparse.ArgumentParser(description=__doc__)
    PARSER.add_argument("source", type=Path, help="Directory containing the four widescreen PNG panels")
    PARSER.add_argument("destination", type=Path, nargs="?", help="Fresh generated-resource directory")
    PARSER.add_argument("--check", action="store_true", help="Validate the inputs without copying them")
    ARGUMENTS = PARSER.parse_args()
    if ARGUMENTS.check == (ARGUMENTS.destination is not None):
        PARSER.error("Use --check or provide a destination, but not both")
    try:
        if ARGUMENTS.check:
            ValidateAssets(ARGUMENTS.source)
        else:
            StageAssets(ARGUMENTS.source, ARGUMENTS.destination)
    except (OSError, ValueError) as ERROR:
        PARSER.exit(1, f"[RED] widescreen artwork: {ERROR}\n")


if __name__ == "__main__":
    Main()
