import inspect
import os
import sys
from pathlib import Path
import tempfile
import unittest


PLUGIN_DIR = Path(__file__).resolve().parents[1] / "3D_model_view"
sys.path.insert(0, str(PLUGIN_DIR))

from model_view_3d_kernel import (
    COLORBAR_FONT,
    _set_colorbar_style,
    apply_view,
    dispatch_action,
    save_named_profile,
)


class FakeAnnotationOptions(object):
    def __init__(self):
        self.values = None

    def setValues(self, **values):
        self.values = values


class FakeViewport(object):
    def __init__(self):
        self.viewportAnnotationOptions = FakeAnnotationOptions()


class ColorbarStyleTests(unittest.TestCase):
    def test_colorbar_style_uses_arial_bold_17(self):
        viewport = FakeViewport()

        _set_colorbar_style(viewport)

        self.assertEqual(
            viewport.viewportAnnotationOptions.values,
            {
                "legendFont":
                    "-*-arial-bold-r-normal-*-*-170-*-*-p-*-*-*"
            },
        )
        self.assertIn("arial-bold", COLORBAR_FONT)
        self.assertIn("-170-", COLORBAR_FONT)

    def test_save_named_profile_uses_selected_view(self):
        with tempfile.TemporaryDirectory() as directory:
            saved = save_named_profile(
                "XY crop",
                0.5,
                0.5,
                view_name="XY",
                path=os.path.join(directory, "profiles.json"),
            )

        self.assertEqual(saved["camera_direction"], (0.0, 0.0, -1.0))
        self.assertEqual(saved["camera_up"], (0.0, 1.0, 0.0))

    def test_kernel_actions_default_to_standard_view(self):
        for function in (apply_view, dispatch_action, save_named_profile):
            with self.subTest(function=function.__name__):
                parameter = inspect.signature(function).parameters["view_name"]
                self.assertEqual(parameter.default, "Standard (oblique)")


if __name__ == "__main__":
    unittest.main()
