import sys
from pathlib import Path
import unittest


PLUGIN_DIR = Path(__file__).resolve().parents[1] / "3D_model_view"
sys.path.insert(0, str(PLUGIN_DIR))

from model_view_3d_kernel import COLORBAR_FONT, _set_colorbar_style


class FakeAnnotationOptions(object):
    def __init__(self):
        self.values = None

    def setValues(self, **values):
        self.values = values


class FakeViewport(object):
    def __init__(self):
        self.viewportAnnotationOptions = FakeAnnotationOptions()


class ColorbarStyleTests(unittest.TestCase):
    def test_colorbar_style_uses_arial_bold_16(self):
        viewport = FakeViewport()

        _set_colorbar_style(viewport)

        self.assertEqual(
            viewport.viewportAnnotationOptions.values,
            {"legendFont": COLORBAR_FONT},
        )
        self.assertIn("arial-bold", COLORBAR_FONT)
        self.assertIn("-160-", COLORBAR_FONT)


if __name__ == "__main__":
    unittest.main()
