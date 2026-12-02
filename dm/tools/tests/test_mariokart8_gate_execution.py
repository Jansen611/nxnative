"""Execute the actual 4.0.1 camera gate instructions on an Apple Silicon host."""
import importlib.util
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import unittest

REPOSITORY = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPOSITORY / "dm/tools"))
SPECIFICATION = importlib.util.spec_from_file_location(
    "mariokart8_gate_execution", REPOSITORY / "dm/games/0100152000022000/patches.py"
)
PROFILE = importlib.util.module_from_spec(SPECIFICATION)
SPECIFICATION.loader.exec_module(PROFILE)


@unittest.skipUnless(sys.platform == "darwin" and platform.machine() == "arm64", "requires Apple Silicon")
class MarioKartCameraGateExecution(unittest.TestCase):
    # Execute the candidate gate for pause, conflicting tags and unknown mask bits.
    def test_candidate_gate_on_conflicting_scene_tags(self):
        WORDS = [word for _, word, _ in PROFILE._cameraWords[:7]]
        self.assertTrue(all(word is not None for word in WORDS))
        INSTRUCTIONS = "\n".join(f'".long 0x{word:08x}\\n"' for word in WORDS)
        SOURCE = r"""
#include <assert.h>
#include <stdint.h>

uint32_t ExecuteCameraGate(const uint32_t *state);
__asm__(
".text\n"
".p2align 2\n"
".globl _ExecuteCameraGate\n"
"_ExecuteCameraGate:\n"
"mov x16, x0\n"
""" + INSTRUCTIONS + r"""
"mov w0, w9\n"
"ret\n"
);

int main(void) {
    _Alignas(16) uint32_t state[0x210 / 4] = {0};
    const uint32_t REQUESTED = 0x400aaaab;
    state[0x200 / 4] = REQUESTED;
    for (uint32_t tags = 0; tags < 0x2000; tags++) {
        state[0x20c / 4] = tags;
        uint32_t expected = (tags == 0x8 || tags == 0x48) ? REQUESTED : 0;
        assert(ExecuteCameraGate(state) == expected);
    }
    state[0x20c / 4] = 0;
    assert(ExecuteCameraGate(state) == 0);
    state[0x20c / 4] = 0x8;
    assert(ExecuteCameraGate(state) == REQUESTED);
    state[0x20c / 4] = 0x8 | 0x40;
    assert(ExecuteCameraGate(state) == REQUESTED);
    state[0x20c / 4] = 0x8 | 0x100;
    assert(ExecuteCameraGate(state) == 0);
    // The candidate rejects conflicts and mask bits it does not recognise.
    state[0x20c / 4] = 0x8 | 0x80;
    assert(ExecuteCameraGate(state) == 0);
    state[0x20c / 4] = 0x8 | 0x200;
    assert(ExecuteCameraGate(state) == 0);
    state[0x20c / 4] = 0x8 | 0x80000000u;
    assert(ExecuteCameraGate(state) == 0);
    state[0x20c / 4] = 0x40;
    assert(ExecuteCameraGate(state) == 0);
    state[0x20c / 4] = 0x8 | 0x20;
    assert(ExecuteCameraGate(state) == 0);
    state[0x200 / 4] = 0;
    state[0x20c / 4] = 0x8;
    assert(ExecuteCameraGate(state) == 0);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as DIRECTORY:
            INPUT = Path(DIRECTORY) / "camera-gate.c"
            OUTPUT = Path(DIRECTORY) / "camera-gate"
            INPUT.write_text(SOURCE)
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", str(INPUT), "-o", str(OUTPUT)],
                           check=True, capture_output=True, text=True)
            subprocess.run([str(OUTPUT)], check=True, capture_output=True, text=True)
