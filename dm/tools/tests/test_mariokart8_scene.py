"""Exercise Mario Kart's candidate artwork classifier with synthetic state."""
from pathlib import Path
import subprocess
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[3]
HEADER = REPO / "dm/games/0100152000022000/widescreen_scene.h"


class MarioKartScene(unittest.TestCase):
    # Unknown, stale, race and conflicting states must not select decorative panels.
    def test_artwork_selection_and_safe_fallback(self):
        SOURCE = r"""
#include <assert.h>
#include "widescreen_scene.h"

int main(void) {
    assert(DmMk8ShouldWidenRace(DM_MK8_TAG_RACE, 1));
    assert(DmMk8ShouldWidenRace(DM_MK8_TAG_RACE | DM_MK8_TAG_RACE_PAUSE, 1));
    assert(!DmMk8ShouldWidenRace(DM_MK8_TAG_RACE, 0));
    assert(!DmMk8ShouldWidenRace(DM_MK8_TAG_RACE | DM_MK8_TAG_EXTRA_RACE_VIEW, 1));
    assert(!DmMk8ShouldWidenRace(DM_MK8_TAG_RACE | DM_MK8_TAG_RACE_TITLE, 1));
    assert(!DmMk8ShouldWidenRace(DM_MK8_TAG_RACE | DM_MK8_TAG_RACE_RESULT, 1));
    assert(!DmMk8ShouldWidenRace(0, 1));
    assert(DmMk8SelectArtwork(DM_MK8_TAG_TITLE_TOP, 1, 0) == DM_MK8_ART_MAIN);
    assert(DmMk8SelectArtwork(DM_MK8_TAG_TITLE_SELECT, 1, 0) == DM_MK8_ART_MAIN);
    assert(DmMk8SelectArtwork(DM_MK8_TAG_MODE, 1, 0) == DM_MK8_ART_BLUE);
    assert(DmMk8SelectArtwork(DM_MK8_TAG_CLASS | DM_MK8_TAG_MODE, 1, 0) == DM_MK8_ART_BLUE);
    assert(DmMk8SelectArtwork(DM_MK8_TAG_CHARACTER | DM_MK8_TAG_CLASS, 1, 0) == DM_MK8_ART_BLUE);
    assert(DmMk8SelectArtwork(DM_MK8_TAG_PARTS | DM_MK8_TAG_COURSE_GP, 1, 0) == DM_MK8_ART_BLUE);
    assert(DmMk8SelectArtwork(DM_MK8_TAG_COURSE_GP | DM_MK8_TAG_RACE_START, 1, 0) == DM_MK8_ART_BLUE);
    assert(DmMk8SelectArtwork(0, 1, 1) == DM_MK8_ART_LOADING);
    assert(DmMk8SelectArtwork(0, 1, 0) == DM_MK8_ART_NONE);
    assert(DmMk8SelectArtwork(0, 0, 1) == DM_MK8_ART_NONE);
    assert(DmMk8SelectArtwork(DM_MK8_TAG_COURSE_GP, 0, 0) == DM_MK8_ART_NONE);
    assert(DmMk8SelectArtwork(DM_MK8_TAG_RACE | DM_MK8_TAG_RACE_PAUSE, 1, 0) == DM_MK8_ART_NONE);
    assert(DmMk8SelectArtwork(DM_MK8_TAG_RACE | DM_MK8_TAG_EXTRA_RACE_VIEW, 1, 0) == DM_MK8_ART_NONE);
    assert(DmMk8SelectArtwork(DM_MK8_TAG_RACE_TITLE | DM_MK8_TAG_TITLE_TOP, 1, 0) == DM_MK8_ART_NONE);
    assert(DmMk8SelectArtwork(DM_MK8_TAG_COURSE_GP | DM_MK8_TAG_RACE, 1, 0) == DM_MK8_ART_NONE);
    assert(DmMk8SelectArtwork(DM_MK8_TAG_TITLE_SELECT | DM_MK8_TAG_MODE, 1, 0) == DM_MK8_ART_NONE);
    assert(DmMk8SelectArtwork(DM_MK8_TAG_MODE | 0x80000000u, 1, 0) == DM_MK8_ART_NONE);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as DIRECTORY:
            ROOT = Path(DIRECTORY)
            INPUT = ROOT / "scene.c"
            OUTPUT = ROOT / "scene-test"
            INPUT.write_text(SOURCE)
            subprocess.run(
                ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(HEADER.parent), str(INPUT), "-o", str(OUTPUT)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run([str(OUTPUT)], check=True, capture_output=True, text=True)


if __name__ == "__main__":
    unittest.main()
