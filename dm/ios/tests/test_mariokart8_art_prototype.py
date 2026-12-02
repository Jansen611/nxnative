"""Test the deliberately asynchronous Mario Kart iOS artwork prototype."""
import ast
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

POLICY = Path(__file__).resolve().parents[2] / "games/0100152000022000"


class MarioKartArtworkPrototype(unittest.TestCase):
    # Only the selected game profile exposes its optional policy to the compiler.
    def test_policy_is_isolated_to_its_profile(self):
        SOURCE = r"""
#if __has_include(<widescreen_art_policy.h>)
#include <widescreen_art_policy.h>
#endif
#ifdef DM_GAME_WIDESCREEN_ART
int policy_selected = 1;
#else
int policy_selected = 0;
#endif
"""
        GAMES = POLICY.parent
        for GAME_ID, EXPECTED in (("0100152000022000", 1), ("01007EF00011E000", 0),
                                  ("01002B00111A2000", 0), ("010015100B514000", 0)):
            with self.subTest(game=GAME_ID):
                RESULT = subprocess.run(["cc", "-std=c11", "-E", "-P", "-x", "c", "-I", str(GAMES / GAME_ID), "-"],
                                        input=SOURCE, check=True, capture_output=True, text=True)
                self.assertIn(f"int policy_selected = {EXPECTED};", RESULT.stdout)

    # The policy's Build ID must name exactly the profile's scene-tag capability.
    def test_policy_build_matches_registered_capability(self):
        TEXT = (POLICY / "widescreen_art_policy.h").read_text()
        MATCH = re.search(r'^#define DM_GAME_SCENE_TAGS_BUILD "([0-9a-f]{32})"$', TEXT, re.MULTILINE)
        self.assertIsNotNone(MATCH)
        TREE = ast.parse((POLICY / "patches.py").read_text())
        ASSIGNMENT = next(NODE for NODE in TREE.body if isinstance(NODE, ast.Assign) and
                          any(isinstance(TARGET, ast.Name) and TARGET.id == "CAPABILITIES" for TARGET in NODE.targets))
        CAPABILITIES = ast.literal_eval(ASSIGNMENT.value)
        self.assertEqual({BUILD for BUILD, FEATURES in CAPABILITIES.items() if "SCENE_TAGS" in FEATURES}, {MATCH.group(1)})
        self.assertIn("CAMERA_ASPECT", CAPABILITIES[MATCH.group(1)])

    # Exercise every known tag mask in the profile-owned policy.
    def test_profile_policy_tag_masks(self):
        SOURCE = r"""
#include <assert.h>
#include <math.h>
#include "widescreen_art_policy.h"

int main(void) {
    assert(DmGameArtworkSelect(0, 1, 0, 0, 0) == DM_GAME_ART_NONE);
    for (uint32_t tags = 0; tags < 0x2000; tags++) {
        DmGameArtworkState state = {0};
        DmGameArtwork expected = tags == 0x1020 ? DM_GAME_ART_SECOND :
            tags && !(tags & ~0x201u) ? DM_GAME_ART_FIRST :
            tags && !(tags & ~0x1c06u) ? DM_GAME_ART_SECOND : DM_GAME_ART_NONE;
        assert(DmGameArtworkSelect(&state, 1, tags, 0, 1) == expected);
        assert(DmGameArtworkSelect(&state, 0, tags, 0, 2) == DM_GAME_ART_NONE);
        assert(DmGameArtworkSelect(&state, 1, tags, 2.0f, 2) == DM_GAME_ART_NONE);
        assert(DmGameArtworkSelect(&state, 1, tags, 0, -1) == DM_GAME_ART_NONE);
        assert(DmGameArtworkSelect(&state, 1, tags, 0, NAN) == DM_GAME_ART_NONE);
    }
    const double times[] = {0, 15, 16, 30, 30.1};
    for (unsigned index = 0; index < sizeof times / sizeof times[0]; index++) {
        DmGameArtworkState state = {0};
        assert(DmGameArtworkSelect(&state, 1, 0x1020, 0, 10) == DM_GAME_ART_SECOND);
        assert(DmGameArtworkSelect(&state, 1, 0, 0, 10 + times[index]) ==
               (times[index] <= 30 ? DM_GAME_ART_SOLID : DM_GAME_ART_NONE));
    }
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as DIRECTORY:
            INPUT = Path(DIRECTORY) / "compare.c"
            OUTPUT = Path(DIRECTORY) / "compare"
            INPUT.write_text(SOURCE)
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(POLICY),
                            str(INPUT), "-o", str(OUTPUT)], check=True, capture_output=True, text=True)
            subprocess.run([str(OUTPUT)], check=True, capture_output=True, text=True)

    # Unknown tags and wide camera states hide art; loading is only a bounded heuristic.
    def test_candidate_tags_and_loading_heuristic(self):
        SOURCE = r"""
#include <assert.h>
#include "widescreen_art_policy.h"

int main(void) {
    DmGameArtworkState state = {0};
    assert(DmGameArtworkSelect(&state, 0, 0x200, 0, 1) == DM_GAME_ART_NONE);
    assert(DmGameArtworkSelect(&state, 1, 0x200, 0, 1) == DM_GAME_ART_FIRST);
    assert(DmGameArtworkSelect(&state, 1, 0x201, 0, 2) == DM_GAME_ART_FIRST);
    assert(DmGameArtworkSelect(&state, 1, 0x400, 0, 3) == DM_GAME_ART_SECOND);
    assert(DmGameArtworkSelect(&state, 1, 0x800, 0, 4) == DM_GAME_ART_SECOND);
    assert(DmGameArtworkSelect(&state, 1, 0x2, 0, 5) == DM_GAME_ART_SECOND);
    assert(DmGameArtworkSelect(&state, 1, 0x4, 0, 6) == DM_GAME_ART_SECOND);
    assert(DmGameArtworkSelect(&state, 1, 0x1000, 0, 7) == DM_GAME_ART_SECOND);
    assert(DmGameArtworkSelect(&state, 1, 0x1020, 0, 8) == DM_GAME_ART_SECOND);
    assert(DmGameArtworkSelect(&state, 1, 0, 0, 9) == DM_GAME_ART_SOLID);
    assert(DmGameArtworkSelect(&state, 1, 0, 0, 24) == DM_GAME_ART_SOLID);
    assert(DmGameArtworkSelect(&state, 1, 0, 0, 38) == DM_GAME_ART_SOLID);
    assert(DmGameArtworkSelect(&state, 1, 0, 0, 38.1) == DM_GAME_ART_NONE);
    assert(DmGameArtworkSelect(&state, 1, 0x1020, 0, 40) == DM_GAME_ART_SECOND);
    assert(DmGameArtworkSelect(&state, 1, 0x8, 0, 41) == DM_GAME_ART_NONE);
    assert(DmGameArtworkSelect(&state, 1, 0, 0, 42) == DM_GAME_ART_NONE);
    assert(DmGameArtworkSelect(&state, 1, 0x1020, 0, 43) == DM_GAME_ART_SECOND);
    assert(DmGameArtworkSelect(&state, 1, 0, 2.166f, 44) == DM_GAME_ART_NONE);
    assert(DmGameArtworkSelect(&state, 1, 0, 0, 45) == DM_GAME_ART_NONE);
    assert(DmGameArtworkSelect(&state, 1, 0x201 | 0x400, 0, 46) == DM_GAME_ART_NONE);
    assert(DmGameArtworkSelect(&state, 1, 0x80000000u | 0x200, 0, 47) == DM_GAME_ART_NONE);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as DIRECTORY:
            INPUT = Path(DIRECTORY) / "prototype.c"
            OUTPUT = Path(DIRECTORY) / "prototype"
            INPUT.write_text(SOURCE)
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(POLICY),
                            str(INPUT), "-o", str(OUTPUT)], check=True, capture_output=True, text=True)
            subprocess.run([str(OUTPUT)], check=True, capture_output=True, text=True)
