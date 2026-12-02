"""Check the iOS side-art layout without launching a game or simulator."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SOURCES = Path(__file__).resolve().parents[1] / "Sources"


@unittest.skipUnless(sys.platform == "darwin", "CoreGraphics is available on Apple platforms")
class WidescreenArtworkLayout(unittest.TestCase):
    # Preserve the game rectangle, clip narrower panels and cap very wide ones.
    def test_landscape_layout_and_safe_fallback(self):
        SOURCE = r"""
#include <assert.h>
#include <math.h>
#include "DmWidescreenArtLayout.h"

int main(void) {
    const double ARTWORK_ASPECT = 210.0 / 1080.0;
    DmWidescreenArtRects result = DmWidescreenArtLayout(CGRectMake(0, 0, 2340, 1080), CGRectMake(210, 0, 1920, 1080), ARTWORK_ASPECT);
    assert(result.Visible);
    assert(result.LeftPanel.origin.x == 0 && result.LeftPanel.size.width == 210);
    assert(result.RightPanel.origin.x == 2130 && result.RightPanel.size.width == 210);
    assert(result.LeftImage.origin.x == 0 && result.LeftImage.size.width == 210);
    result = DmWidescreenArtLayout(CGRectMake(0, 0, 2160, 1080), CGRectMake(120, 0, 1920, 1080), ARTWORK_ASPECT);
    assert(result.Visible);
    assert(result.LeftPanel.size.width == 120 && result.RightPanel.size.width == 120);
    assert(result.LeftImage.origin.x == -90 && result.RightImage.origin.x == 0);
    result = DmWidescreenArtLayout(CGRectMake(0, 0, 2640, 1080), CGRectMake(360, 0, 1920, 1080), ARTWORK_ASPECT);
    assert(result.Visible);
    assert(result.LeftPanel.origin.x == 150 && result.LeftPanel.size.width == 210);
    assert(result.RightPanel.origin.x == 2280 && result.RightPanel.size.width == 210);
    result = DmWidescreenArtLayout(CGRectMake(0, 0, 2640, 1080), CGRectMake(360, 0, 1920, 1080), 100.0 / 500.0);
    assert(result.Visible && result.LeftImage.size.width == 216 && result.RightImage.size.width == 216);
    assert(!DmWidescreenArtLayout(CGRectMake(0, 0, 1920, 1080), CGRectMake(0, 0, 1920, 1080), ARTWORK_ASPECT).Visible);
    assert(!DmWidescreenArtLayout(CGRectMake(0, 0, 1080, 1920), CGRectMake(0, 0, 1080, 607.5), ARTWORK_ASPECT).Visible);
    assert(!DmWidescreenArtLayout(CGRectMake(0, 0, 2340, 1080), CGRectMake(0, 0, 2340, 1080), ARTWORK_ASPECT).Visible);
    assert(!DmWidescreenArtLayout(CGRectMake(0, 0, 2340, 1080), CGRectMake(-1, 0, 1920, 1080), ARTWORK_ASPECT).Visible);
    assert(!DmWidescreenArtLayout(CGRectMake(0, 0, 2340, 1080), CGRectMake(210, -1, 1920, 1080), ARTWORK_ASPECT).Visible);
    assert(!DmWidescreenArtLayout(CGRectMake(0, 0, 2340, 1080), CGRectMake(NAN, 0, 1920, 1080), ARTWORK_ASPECT).Visible);
    assert(!DmWidescreenArtLayout(CGRectMake(0, 0, 2340, 1080), CGRectMake(210, 0, 1920, 1080), 0).Visible);
    assert(!DmWidescreenArtLayout(CGRectMake(0, 0, 2340, 1080), CGRectMake(210, 0, 1920, 1080), NAN).Visible);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as DIRECTORY:
            ROOT = Path(DIRECTORY)
            INPUT = ROOT / "layout.c"
            OUTPUT = ROOT / "layout-test"
            INPUT.write_text(SOURCE)
            subprocess.run(
                ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(SOURCES), str(INPUT),
                 "-framework", "CoreGraphics", "-o", str(OUTPUT)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run([str(OUTPUT)], check=True, capture_output=True, text=True)


if __name__ == "__main__":
    unittest.main()
