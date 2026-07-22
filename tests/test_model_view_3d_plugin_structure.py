from pathlib import Path
import unittest


PLUGIN_DIR = Path(__file__).resolve().parents[1] / "3D_model_view"


def read_source(name):
    return (PLUGIN_DIR / name).read_text(encoding="utf-8")


class PluginStructureTests(unittest.TestCase):
    def test_form_exposes_view_keyword(self):
        source = read_source("model_view_3d_form.py")

        self.assertIn('"view_name"', source)
        self.assertIn('"Standard (oblique)"', source)

    def test_dialog_has_read_only_view_dropdown_and_all_presets(self):
        source = read_source("model_view_3d_db.py")

        self.assertIn("AFXComboBox", source)
        self.assertIn("setEditable(False)", source)
        for name in (
            "Standard (oblique)",
            "XY",
            "YX",
            "XZ",
            "ZX",
            "YZ",
            "ZY",
        ):
            with self.subTest(name=name):
                self.assertIn('appendItem(text="{0}")'.format(name), source)

    def test_plugin_registers_version_2_and_view_feature(self):
        source = read_source("model_view_3d_plugin.py")

        self.assertIn('version="2.0.0"', source)
        self.assertIn("selectable camera views", source)


if __name__ == "__main__":
    unittest.main()
