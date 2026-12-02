"""Check that optional side artwork is staged without requiring game assets."""
import importlib.util
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile

from ipa_pack_fixture import ARTWORK, REPO, run_step

TOOL = Path(__file__).resolve().parents[1] / "tools/stage_widescreen_art.py"
SPEC = importlib.util.spec_from_file_location("stage_widescreen_art", TOOL)
STAGING = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STAGING)
MANIFEST = Path(__file__).resolve().parents[2] / "games/0100152000022000/widescreen_art.json"
CONFIG = STAGING.LoadManifest(MANIFEST)


class WidescreenArtwork(unittest.TestCase):
    # Exercise the real shell step with and without a game's artwork policy.
    def test_build_step_uses_only_profile_artwork(self):
        with tempfile.TemporaryDirectory() as DIRECTORY:
            ROOT = Path(DIRECTORY)
            (ROOT / "tools").symlink_to(REPO / "dm/ios/tools", target_is_directory=True)
            (ROOT / "Gen/dm").mkdir(parents=True)
            PROFILE = ROOT / "profile"
            PROFILE.mkdir()
            (PROFILE / "widescreen_art.json").write_bytes(MANIFEST.read_bytes())
            (PROFILE / "widescreen_art_policy.h").write_text("policy")
            HEADER = STAGING.PNG_SIGNATURE + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", *CONFIG["size"])
            for NAME in CONFIG["panels"]:
                (PROFILE / NAME).write_bytes(HEADER + NAME.encode())
            RESULT = run_step(ARTWORK, ROOT, "0100152000022000", GD=str(PROFILE), DM_PYTHON=sys.executable)
            self.assertEqual(RESULT.returncode, 0, RESULT.stderr)
            DESTINATION = ROOT / "Gen/dm/widescreen-art"
            self.assertEqual(STAGING.LoadManifest(DESTINATION / STAGING.MANIFEST_NAME), CONFIG)
            for NAME in CONFIG["panels"]:
                self.assertEqual((DESTINATION / NAME).read_bytes(), (PROFILE / NAME).read_bytes())

            OTHER = ROOT / "other"
            OTHER.mkdir()
            shutil.rmtree(DESTINATION)
            RESULT = run_step(ARTWORK, ROOT, "01007EF00011E000", GD=str(OTHER), DM_PYTHON=sys.executable,
                              DM_WIDESCREEN_ART_DIR=str(PROFILE))
            self.assertEqual(RESULT.returncode, 0, RESULT.stderr)
            self.assertFalse(DESTINATION.exists())
            (OTHER / "widescreen_art.json").write_bytes(MANIFEST.read_bytes())
            RESULT = run_step(ARTWORK, ROOT, "01007EF00011E000", GD=str(OTHER), DM_PYTHON=sys.executable)
            self.assertNotEqual(RESULT.returncode, 0)
            self.assertFalse(DESTINATION.exists())
            (OTHER / "widescreen_art.json").unlink()
            (OTHER / "widescreen_art_policy.h").write_text("policy")
            RESULT = run_step(ARTWORK, ROOT, "01007EF00011E000", GD=str(OTHER), DM_PYTHON=sys.executable)
            self.assertNotEqual(RESULT.returncode, 0)
            self.assertFalse(DESTINATION.exists())

    # Four correctly sized panels are copied byte-for-byte.
    def test_stages_four_panels(self):
        with tempfile.TemporaryDirectory() as DIRECTORY:
            ROOT = Path(DIRECTORY)
            SOURCE = ROOT / "source"
            SOURCE.mkdir()
            HEADER = STAGING.PNG_SIGNATURE + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", *CONFIG["size"])
            for NAME in CONFIG["panels"]:
                (SOURCE / NAME).write_bytes(HEADER + NAME.encode())
            DESTINATION = ROOT / "generated" / "widescreen-art"
            STAGING.StageAssets(SOURCE, DESTINATION, MANIFEST)
            self.assertEqual(sorted(PATH.name for PATH in DESTINATION.iterdir()), sorted([*CONFIG["panels"], STAGING.MANIFEST_NAME]))
            self.assertEqual((DESTINATION / STAGING.MANIFEST_NAME).read_bytes(), MANIFEST.read_bytes())
            for NAME in CONFIG["panels"]:
                self.assertEqual((SOURCE / NAME).read_bytes(), (DESTINATION / NAME).read_bytes())

    # A missing or incorrectly sized panel must fail before any destination is created.
    def test_rejects_incomplete_artwork_before_copying(self):
        with tempfile.TemporaryDirectory() as DIRECTORY:
            ROOT = Path(DIRECTORY)
            SOURCE = ROOT / "source"
            SOURCE.mkdir()
            HEADER = STAGING.PNG_SIGNATURE + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", *CONFIG["size"])
            for NAME in CONFIG["panels"][:-1]:
                (SOURCE / NAME).write_bytes(HEADER)
            DESTINATION = ROOT / "generated" / "widescreen-art"
            with self.assertRaises(ValueError):
                STAGING.StageAssets(SOURCE, DESTINATION, MANIFEST)
            self.assertFalse(DESTINATION.exists())
            (SOURCE / CONFIG["panels"][-1]).write_bytes(
                STAGING.PNG_SIGNATURE + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", 1, 1)
            )
            with self.assertRaises(ValueError):
                STAGING.StageAssets(SOURCE, DESTINATION, MANIFEST)
            self.assertFalse(DESTINATION.exists())

    # Existing generated resources are never silently overwritten by the helper.
    def test_rejects_existing_destination(self):
        with tempfile.TemporaryDirectory() as DIRECTORY:
            ROOT = Path(DIRECTORY)
            SOURCE = ROOT / "source"
            SOURCE.mkdir()
            HEADER = STAGING.PNG_SIGNATURE + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", *CONFIG["size"])
            for NAME in CONFIG["panels"]:
                (SOURCE / NAME).write_bytes(HEADER)
            DESTINATION = ROOT / "widescreen-art"
            DESTINATION.mkdir()
            MARKER = DESTINATION / "keep"
            MARKER.write_text("unchanged")
            with self.assertRaises(FileExistsError):
                STAGING.StageAssets(SOURCE, DESTINATION, MANIFEST)
            self.assertEqual(MARKER.read_text(), "unchanged")

    # The wrapper can validate its input before any potentially expensive build.
    def test_check_mode_does_not_stage(self):
        with tempfile.TemporaryDirectory() as DIRECTORY:
            ROOT = Path(DIRECTORY)
            SOURCE = ROOT / "source"
            SOURCE.mkdir()
            HEADER = STAGING.PNG_SIGNATURE + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", *CONFIG["size"])
            for NAME in CONFIG["panels"]:
                (SOURCE / NAME).write_bytes(HEADER)
            subprocess.run([sys.executable, str(TOOL), "--manifest", str(MANIFEST), "--check", str(SOURCE)], check=True, capture_output=True, text=True)
            self.assertEqual(sorted(PATH.name for PATH in ROOT.iterdir()), ["source"])
            (SOURCE / CONFIG["panels"][0]).unlink()
            RESULT = subprocess.run([sys.executable, str(TOOL), "--manifest", str(MANIFEST), "--check", str(SOURCE)], capture_output=True, text=True)
            self.assertNotEqual(RESULT.returncode, 0)
            self.assertIn("Missing widescreen artwork", RESULT.stderr)

    # The ordinary IPA packer retains the generated dm resource folder.
    def test_generated_art_is_in_packed_app(self):
        with tempfile.TemporaryDirectory() as DIRECTORY:
            ROOT = Path(DIRECTORY)
            SOURCE = ROOT / "source"
            SOURCE.mkdir()
            HEADER = STAGING.PNG_SIGNATURE + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", *CONFIG["size"])
            for NAME in CONFIG["panels"]:
                (SOURCE / NAME).write_bytes(HEADER + NAME.encode())
            APP = ROOT / "DmIOS.app"
            STAGING.StageAssets(SOURCE, APP / "dm/widescreen-art", MANIFEST)
            ARCHIVE = ROOT / "test.ipa"
            PACKER = TOOL.with_name("pack_ipa.py")
            subprocess.run(
                [sys.executable, str(PACKER), str(ARCHIVE), f"Payload/DmIOS.app={APP}"],
                check=True, capture_output=True, text=True,
            )
            with zipfile.ZipFile(ARCHIVE) as IPA:
                for NAME in CONFIG["panels"]:
                    self.assertEqual(
                        IPA.read(f"Payload/DmIOS.app/dm/widescreen-art/{NAME}"),
                        (SOURCE / NAME).read_bytes(),
                    )
                self.assertEqual(IPA.read("Payload/DmIOS.app/dm/widescreen-art/widescreen_art.json"), MANIFEST.read_bytes())

    # Another profile can use different panel names, sizes and colours.
    def test_other_profile_manifest_and_unsafe_names(self):
        with tempfile.TemporaryDirectory() as DIRECTORY:
            ROOT = Path(DIRECTORY)
            SOURCE = ROOT / "source"
            SOURCE.mkdir()
            OTHER = {"panels": ["a.png", "b.png", "c.png", "d.png"], "size": [100, 500], "background": [1, 2, 3]}
            OTHER_MANIFEST = ROOT / "other.json"
            OTHER_MANIFEST.write_text(json.dumps(OTHER))
            HEADER = STAGING.PNG_SIGNATURE + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", *OTHER["size"])
            for NAME in OTHER["panels"]:
                (SOURCE / NAME).write_bytes(HEADER)
            DESTINATION = ROOT / "generated"
            STAGING.StageAssets(SOURCE, DESTINATION, OTHER_MANIFEST)
            self.assertEqual(STAGING.LoadManifest(DESTINATION / STAGING.MANIFEST_NAME), OTHER)
            OTHER["panels"][0] = "../outside.png"
            OTHER_MANIFEST.write_text(json.dumps(OTHER))
            with self.assertRaises(ValueError):
                STAGING.LoadManifest(OTHER_MANIFEST)


if __name__ == "__main__":
    unittest.main()
