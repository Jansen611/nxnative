"""Test the deliberately asynchronous Mario Kart iOS artwork prototype."""
from pathlib import Path
import subprocess
import tempfile
import unittest

SOURCES = Path(__file__).resolve().parents[1] / "Sources"


class MarioKartArtworkPrototype(unittest.TestCase):
    # Unknown tags and wide camera states hide art; loading is only a bounded heuristic.
    def test_candidate_tags_and_loading_heuristic(self):
        SOURCE = r"""
#include <assert.h>
#include "DmWidescreenArtPrototype.h"

int main(void) {
    DmMk8PrototypeState state = {0};
    assert(DmMk8PrototypeSelect(&state, 0, 0x200, 0, 1) == DM_MK8_PROTOTYPE_NONE);
    assert(DmMk8PrototypeSelect(&state, 1, 0x200, 0, 1) == DM_MK8_PROTOTYPE_MAIN);
    assert(DmMk8PrototypeSelect(&state, 1, 0x201, 0, 2) == DM_MK8_PROTOTYPE_MAIN);
    assert(DmMk8PrototypeSelect(&state, 1, 0x400, 0, 3) == DM_MK8_PROTOTYPE_BLUE);
    assert(DmMk8PrototypeSelect(&state, 1, 0x800, 0, 4) == DM_MK8_PROTOTYPE_BLUE);
    assert(DmMk8PrototypeSelect(&state, 1, 0x2, 0, 5) == DM_MK8_PROTOTYPE_BLUE);
    assert(DmMk8PrototypeSelect(&state, 1, 0x4, 0, 6) == DM_MK8_PROTOTYPE_BLUE);
    assert(DmMk8PrototypeSelect(&state, 1, 0x1000, 0, 7) == DM_MK8_PROTOTYPE_BLUE);
    assert(DmMk8PrototypeSelect(&state, 1, 0x1020, 0, 8) == DM_MK8_PROTOTYPE_BLUE);
    assert(DmMk8PrototypeSelect(&state, 1, 0, 0, 9) == DM_MK8_PROTOTYPE_LOADING);
    assert(DmMk8PrototypeSelect(&state, 1, 0, 0, 24) == DM_MK8_PROTOTYPE_LOADING);
    assert(DmMk8PrototypeSelect(&state, 1, 0, 0, 38) == DM_MK8_PROTOTYPE_LOADING);
    assert(DmMk8PrototypeSelect(&state, 1, 0, 0, 38.1) == DM_MK8_PROTOTYPE_NONE);
    assert(DmMk8PrototypeSelect(&state, 1, 0x1020, 0, 40) == DM_MK8_PROTOTYPE_BLUE);
    assert(DmMk8PrototypeSelect(&state, 1, 0x8, 0, 41) == DM_MK8_PROTOTYPE_NONE);
    assert(DmMk8PrototypeSelect(&state, 1, 0, 0, 42) == DM_MK8_PROTOTYPE_NONE);
    assert(DmMk8PrototypeSelect(&state, 1, 0x1020, 0, 43) == DM_MK8_PROTOTYPE_BLUE);
    assert(DmMk8PrototypeSelect(&state, 1, 0, 2.166f, 44) == DM_MK8_PROTOTYPE_NONE);
    assert(DmMk8PrototypeSelect(&state, 1, 0, 0, 45) == DM_MK8_PROTOTYPE_NONE);
    assert(DmMk8PrototypeSelect(&state, 1, 0x201 | 0x400, 0, 46) == DM_MK8_PROTOTYPE_NONE);
    assert(DmMk8PrototypeSelect(&state, 1, 0x80000000u | 0x200, 0, 47) == DM_MK8_PROTOTYPE_NONE);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as DIRECTORY:
            INPUT = Path(DIRECTORY) / "prototype.c"
            OUTPUT = Path(DIRECTORY) / "prototype"
            INPUT.write_text(SOURCE)
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(SOURCES),
                            str(INPUT), "-o", str(OUTPUT)], check=True, capture_output=True, text=True)
            subprocess.run([str(OUTPUT)], check=True, capture_output=True, text=True)
