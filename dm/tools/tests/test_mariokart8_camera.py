"""Check the 4.0.1 experimental camera stub's control flow without game files."""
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


class CameraStub(unittest.TestCase):
    # The generated branches must land on the declared labels within the stub.
    def test_guard_targets(self):
        START = 0x13936bc
        WORDS = []
        SITES = []
        CUTS = []
        CONTEXT = SimpleNamespace(
            state=0x136c000,
            here=lambda: START + len(WORDS) * 4,
            emit=WORDS.append,
            site=lambda *args: SITES.append(args),
            put=lambda *args: CUTS.append(args),
        )
        PROFILE.STUBS[BUILD_ID](CONTEXT)
        self.assertEqual(SITES, [(0x3cc4e0, 'e00314aa')])
        self.assertEqual(WORDS[-2:], [0xaa1403e0, 0xd65f03c0])
        LABELS = {label: START + 4 * (1 + index) for index, (label, _, _) in enumerate(PROFILE.CAMERA_WORDS) if label}
        BRANCH_COUNT = 0
        for index, (_, _, branch) in enumerate(PROFILE.CAMERA_WORDS):
            if not branch:
                continue
            word = WORDS[index + 1]
            kind, _, target = branch
            immediate = word & 0x3ffffff if kind == 'b' else (word >> 5) & 0x7ffff
            sign_bit = 0x2000000 if kind == 'b' else 0x40000
            if immediate & sign_bit:
                immediate -= sign_bit * 2
            self.assertEqual(START + (index + 1) * 4 + immediate * 4, LABELS[target])
            BRANCH_COUNT += 1
        self.assertEqual(BRANCH_COUNT, 11)
        self.assertEqual(WORDS[-4:-2], [0x91081210, 0x889ffe09])
        self.assertEqual(CUTS[0][0], 0x3cc4e0)
        self.assertEqual(CUTS[0][1][0], 0x94000000 | ((START - 0x3cc4e0) // 4))
        self.assertEqual(PROFILE.CAPABILITIES[BUILD_ID], ('CAMERA_ASPECT',))


if __name__ == '__main__':
    unittest.main()
