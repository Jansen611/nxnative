"""Check that optional side artwork is staged without requiring game assets."""
import importlib.util
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile


TOOL = Path(__file__).resolve().parents[1] / "tools/stage_widescreen_art.py"
SPEC = importlib.util.spec_from_file_location("stage_widescreen_art", TOOL)
STAGING = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STAGING)


class WidescreenArtwork(unittest.TestCase):
    # Four correctly sized panels are copied byte-for-byte.
    def test_stages_four_panels(self):
        with tempfile.TemporaryDirectory() as DIRECTORY:
            ROOT = Path(DIRECTORY)
            SOURCE = ROOT / "source"
            SOURCE.mkdir()
            HEADER = STAGING.PNG_SIGNATURE + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", *STAGING.EXPECTED_SIZE)
            for NAME in STAGING.ASSET_NAMES:
                (SOURCE / NAME).write_bytes(HEADER + NAME.encode())
            DESTINATION = ROOT / "generated" / "widescreen-art"
            STAGING.StageAssets(SOURCE, DESTINATION)
            self.assertEqual(sorted(PATH.name for PATH in DESTINATION.iterdir()), sorted(STAGING.ASSET_NAMES))
            for NAME in STAGING.ASSET_NAMES:
                self.assertEqual((SOURCE / NAME).read_bytes(), (DESTINATION / NAME).read_bytes())

    # A missing or incorrectly sized panel must fail before any destination is created.
    def test_rejects_incomplete_artwork_before_copying(self):
        with tempfile.TemporaryDirectory() as DIRECTORY:
            ROOT = Path(DIRECTORY)
            SOURCE = ROOT / "source"
            SOURCE.mkdir()
            HEADER = STAGING.PNG_SIGNATURE + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", *STAGING.EXPECTED_SIZE)
            for NAME in STAGING.ASSET_NAMES[:-1]:
                (SOURCE / NAME).write_bytes(HEADER)
            DESTINATION = ROOT / "generated" / "widescreen-art"
            with self.assertRaises(ValueError):
                STAGING.StageAssets(SOURCE, DESTINATION)
            self.assertFalse(DESTINATION.exists())
            (SOURCE / STAGING.ASSET_NAMES[-1]).write_bytes(
                STAGING.PNG_SIGNATURE + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", 1, 1)
            )
            with self.assertRaises(ValueError):
                STAGING.StageAssets(SOURCE, DESTINATION)
            self.assertFalse(DESTINATION.exists())

    # Existing generated resources are never silently overwritten by the helper.
    def test_rejects_existing_destination(self):
        with tempfile.TemporaryDirectory() as DIRECTORY:
            ROOT = Path(DIRECTORY)
            SOURCE = ROOT / "source"
            SOURCE.mkdir()
            HEADER = STAGING.PNG_SIGNATURE + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", *STAGING.EXPECTED_SIZE)
            for NAME in STAGING.ASSET_NAMES:
                (SOURCE / NAME).write_bytes(HEADER)
            DESTINATION = ROOT / "widescreen-art"
            DESTINATION.mkdir()
            MARKER = DESTINATION / "keep"
            MARKER.write_text("unchanged")
            with self.assertRaises(FileExistsError):
                STAGING.StageAssets(SOURCE, DESTINATION)
            self.assertEqual(MARKER.read_text(), "unchanged")

    # The wrapper can validate its input before any potentially expensive build.
    def test_check_mode_does_not_stage(self):
        with tempfile.TemporaryDirectory() as DIRECTORY:
            ROOT = Path(DIRECTORY)
            SOURCE = ROOT / "source"
            SOURCE.mkdir()
            HEADER = STAGING.PNG_SIGNATURE + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", *STAGING.EXPECTED_SIZE)
            for NAME in STAGING.ASSET_NAMES:
                (SOURCE / NAME).write_bytes(HEADER)
            subprocess.run([sys.executable, str(TOOL), "--check", str(SOURCE)], check=True, capture_output=True, text=True)
            self.assertEqual(sorted(PATH.name for PATH in ROOT.iterdir()), ["source"])
            (SOURCE / STAGING.ASSET_NAMES[0]).unlink()
            RESULT = subprocess.run([sys.executable, str(TOOL), "--check", str(SOURCE)], capture_output=True, text=True)
            self.assertNotEqual(RESULT.returncode, 0)
            self.assertIn("Missing widescreen artwork", RESULT.stderr)

    # The ordinary IPA packer retains the generated dm resource folder.
    def test_generated_art_is_in_packed_app(self):
        with tempfile.TemporaryDirectory() as DIRECTORY:
            ROOT = Path(DIRECTORY)
            SOURCE = ROOT / "source"
            SOURCE.mkdir()
            HEADER = STAGING.PNG_SIGNATURE + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", *STAGING.EXPECTED_SIZE)
            for NAME in STAGING.ASSET_NAMES:
                (SOURCE / NAME).write_bytes(HEADER + NAME.encode())
            APP = ROOT / "DmIOS.app"
            STAGING.StageAssets(SOURCE, APP / "dm/widescreen-art")
            ARCHIVE = ROOT / "test.ipa"
            PACKER = TOOL.with_name("pack_ipa.py")
            subprocess.run(
                [sys.executable, str(PACKER), str(ARCHIVE), f"Payload/DmIOS.app={APP}"],
                check=True, capture_output=True, text=True,
            )
            with zipfile.ZipFile(ARCHIVE) as IPA:
                for NAME in STAGING.ASSET_NAMES:
                    self.assertEqual(
                        IPA.read(f"Payload/DmIOS.app/dm/widescreen-art/{NAME}"),
                        (SOURCE / NAME).read_bytes(),
                    )


if __name__ == "__main__":
    unittest.main()
