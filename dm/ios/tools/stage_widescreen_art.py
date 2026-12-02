#!/usr/bin/env python3
"""Stage the optional widescreen side artwork into the generated app resources."""
import argparse
import json
from pathlib import Path
import shutil
import struct


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MANIFEST_NAME = "widescreen_art.json"


# Validate the game profile's panel names, dimensions and background colour.
def LoadManifest(manifestPath):
    with manifestPath.open("r", encoding="utf-8") as STREAM:
        MANIFEST = json.load(STREAM)
    if not isinstance(MANIFEST, dict):
        raise ValueError("Widescreen artwork manifest must be an object")
    NAMES, SIZE, BACKGROUND = (MANIFEST.get(KEY) for KEY in ("panels", "size", "background"))
    if (not isinstance(NAMES, list) or len(NAMES) != 4 or
            any(not isinstance(NAME, str) or not NAME or NAME in (".", "..") or
                "/" in NAME or "\\" in NAME or not NAME.lower().endswith(".png") for NAME in NAMES) or
            len(set(NAMES)) != 4):
        raise ValueError("Widescreen artwork needs four distinct PNG filenames")
    if not isinstance(SIZE, list) or len(SIZE) != 2 or any(type(VALUE) is not int or not 0 < VALUE <= 8192 for VALUE in SIZE):
        raise ValueError("Widescreen artwork size must contain two positive dimensions")
    if (not isinstance(BACKGROUND, list) or len(BACKGROUND) != 3 or
            any(type(VALUE) is not int or not 0 <= VALUE <= 255 for VALUE in BACKGROUND)):
        raise ValueError("Widescreen artwork background must contain three colour bytes")
    return MANIFEST


# Check the PNG header and profile dimensions before staging any panel.
def ValidateAssets(sourceDirectory, manifest):
    ASSETS = []
    for NAME in manifest["panels"]:
        PATH = sourceDirectory / NAME
        if not PATH.is_file():
            raise ValueError(f"Missing widescreen artwork: {PATH}")
        with PATH.open("rb") as IMAGE:
            HEADER = IMAGE.read(24)
        if (len(HEADER) != 24 or HEADER[:8] != PNG_SIGNATURE or
                HEADER[8:12] != struct.pack(">I", 13) or HEADER[12:16] != b"IHDR"):
            raise ValueError(f"Not a PNG image: {PATH}")
        SIZE = struct.unpack(">II", HEADER[16:24])
        if SIZE != tuple(manifest["size"]):
            raise ValueError(f"Unexpected artwork size {SIZE} for {PATH}; expected {tuple(manifest['size'])}")
        ASSETS.append(PATH)
    return ASSETS


# Copy the profile manifest and named artwork into a fresh resource directory.
def StageAssets(sourceDirectory, destinationDirectory, manifestPath):
    MANIFEST = LoadManifest(manifestPath)
    ASSETS = ValidateAssets(sourceDirectory, MANIFEST)
    destinationDirectory.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(manifestPath, destinationDirectory / MANIFEST_NAME)
    for ASSET in ASSETS:
        shutil.copyfile(ASSET, destinationDirectory / ASSET.name)


# Accept external source and generated destination paths at build time.
def Main():
    PARSER = argparse.ArgumentParser(description=__doc__)
    PARSER.add_argument("source", type=Path, help="Directory containing the four widescreen PNG panels")
    PARSER.add_argument("destination", type=Path, nargs="?", help="Fresh generated-resource directory")
    PARSER.add_argument("--manifest", type=Path, required=True, help="Selected game profile's artwork manifest")
    PARSER.add_argument("--check", action="store_true", help="Validate the inputs without copying them")
    ARGUMENTS = PARSER.parse_args()
    if ARGUMENTS.check == (ARGUMENTS.destination is not None):
        PARSER.error("Use --check or provide a destination, but not both")
    try:
        if ARGUMENTS.check:
            ValidateAssets(ARGUMENTS.source, LoadManifest(ARGUMENTS.manifest))
        else:
            StageAssets(ARGUMENTS.source, ARGUMENTS.destination, ARGUMENTS.manifest)
    except (OSError, ValueError) as ERROR:
        PARSER.exit(1, f"[RED] widescreen artwork: {ERROR}\n")


if __name__ == "__main__":
    Main()
