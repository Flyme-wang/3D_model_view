import sys
from pathlib import Path
import unittest


PLUGIN_DIR = Path(__file__).resolve().parents[1] / "3D_model_view"
sys.path.insert(0, str(PLUGIN_DIR))

from model_view_3d_core import DEFAULT_VIEW_NAME, VIEW_NAMES, resolve_view


EXPECTED = {
    "XY": ((0.0, 0.0, -1.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)),
    "YX": ((0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
    "XZ": ((0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)),
    "ZX": ((0.0, -1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
    "YZ": ((-1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)),
    "ZY": ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
}


def cross(first, second):
    return (
        first[1] * second[2] - first[2] * second[1],
        first[2] * second[0] - first[0] * second[2],
        first[0] * second[1] - first[1] * second[0],
    )


class ViewPresetTests(unittest.TestCase):
    def test_all_view_presets_have_expected_screen_axes(self):
        self.assertEqual(DEFAULT_VIEW_NAME, "Standard (oblique)")
        self.assertEqual(
            VIEW_NAMES,
            (DEFAULT_VIEW_NAME, "XY", "YX", "XZ", "ZX", "YZ", "ZY"),
        )
        for name, (direction, up, right) in EXPECTED.items():
            with self.subTest(name=name):
                actual_direction, actual_up = resolve_view(name)
                self.assertEqual(actual_direction, direction)
                self.assertEqual(actual_up, up)
                self.assertEqual(cross(actual_direction, actual_up), right)

    def test_standard_view_uses_existing_oblique_camera(self):
        direction, camera_up = resolve_view(DEFAULT_VIEW_NAME)

        self.assertAlmostEqual(sum(value * value for value in direction), 1.0)
        self.assertAlmostEqual(sum(value * value for value in camera_up), 1.0)
        self.assertNotIn(direction, [value[0] for value in EXPECTED.values()])

    def test_unknown_view_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown view orientation"):
            resolve_view("perspective-ish")


if __name__ == "__main__":
    unittest.main()
