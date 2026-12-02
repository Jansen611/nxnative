"""Check the 4.0.1 widescreen stubs' placement and control flow without game files."""
import importlib.util
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / 'dm/tools'))
SPEC = importlib.util.spec_from_file_location('mariokart8_patches', REPO / 'dm/games/0100152000022000/patches.py')
PROFILE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROFILE)
BUILD_ID = '158c0c7399aabd7bf83795c2ef3484c7'


# Sign-extend a relative branch immediate and return its target address.
def BranchTarget(word, at):
    if word >> 26 == 0b000101:
        immediate = word & 0x3FFFFFF
        if immediate & 0x2000000: immediate -= 0x4000000
    else:
        immediate = (word >> 5) & 0x7FFFF
        if immediate & 0x40000: immediate -= 0x80000
    return at + immediate * 4


class WidescreenStubs(unittest.TestCase):
    # Both stubs install at their verified sites, and every branch lands where intended.
    def test_stub_layout(self):
        START = 0x13936BC
        WORDS, SITES, CUTS = [], [], []
        CONTEXT = SimpleNamespace(state=0x136C000, here=lambda: START + len(WORDS) * 4,
                                  emit=WORDS.append, site=lambda *a: SITES.append(a),
                                  put=lambda *a: CUTS.append(a))
        PROFILE.STUBS[BUILD_ID](CONTEXT)
        self.assertEqual(SITES, [(0x3CC4E0, 'e00314aa'), (PROFILE.SCENE_TAG_SITE, PROFILE.SCENE_TAG_ORIGINAL)])
        self.assertEqual(PROFILE.CAPABILITIES[BUILD_ID], ('CAMERA_ASPECT', 'SCENE_TAGS'))
        self.assertEqual(CUTS[0][0], 0x3CC4E0)
        self.assertEqual(CUTS[1][0], PROFILE.SCENE_TAG_SITE)
        TAG_START = START + 4 * (1 + len(PROFILE.CAMERA_WORDS))
        self.assertEqual(CUTS[1][1][0], 0x94000000 | ((TAG_START - PROFILE.SCENE_TAG_SITE) // 4))

        LABELS = {label: START + 4 * (1 + index) for index, (label, _, _) in enumerate(PROFILE.CAMERA_WORDS) if label}
        for index, (_, _, branch) in enumerate(PROFILE.CAMERA_WORDS):
            if branch:
                self.assertEqual(BranchTarget(WORDS[index + 1], START + (index + 1) * 4), LABELS[branch[2]])
        self.assertEqual(WORDS[2:8], [0x91083211, 0x88DFFE31, 0x7218023F, 0x1A9F0129, 0x721D023F, 0x1A9F1129])

        TAG = WORDS[1 + len(PROFILE.CAMERA_WORDS):]
        head, chain = len(PROFILE.SCENE_HEAD), len(PROFILE.SCENE_CHAIN)
        finish_at = head + 1 + chain
        menu_at = finish_at + len(PROFILE.SCENE_FINISH)
        self.assertEqual(len(TAG), menu_at + len(PROFILE.SCENE_MENU))
        self.assertEqual(TAG[:head], list(PROFILE.SCENE_HEAD))
        self.assertEqual(TAG[finish_at + 4:finish_at + 6], [0xB9800BE8, 0xD65F03C0])
        for index in (2, 4):
            self.assertEqual(BranchTarget(TAG[index], TAG_START + 4 * index), TAG_START + 4 * finish_at)
        self.assertEqual(BranchTarget(TAG[head], TAG_START + 4 * head), TAG_START + 4 * menu_at)
        self.assertEqual(BranchTarget(TAG[len(TAG) - 1], TAG_START + 4 * (len(TAG) - 1)), TAG_START + 4 * (head + 1))
        self.assertEqual(BranchTarget(TAG[finish_at - 1], TAG_START + 4 * (finish_at - 1)), TAG_START + 4 * 6)   # loop back to the scan


if __name__ == '__main__':
    unittest.main()
