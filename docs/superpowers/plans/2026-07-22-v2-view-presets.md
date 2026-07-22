# 3D Model View 2.0 View Presets Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Release plugin version 2.0.0 with Arial Bold 17 colorbar text and a dropdown for Standard, XY, YX, XZ, ZX, YZ, and ZY camera presets.

**Architecture:** Keep preset definitions and validation in the Abaqus-independent core, pass one `view_name` keyword through the AFX form/dialog into the kernel, and reuse the existing profile vector schema. Apply camera changes only from existing action buttons so selecting a dropdown item never rebuilds a large ODB display group.

**Tech Stack:** Abaqus/CAE 2024 Python and AFX API, Python `unittest`, Git, GitHub CLI

---

### Task 1: Add tested axis-aligned view presets

**Files:**
- Create: `tests/test_model_view_3d_core.py`
- Modify: `3D_model_view/model_view_3d_core.py`

- [ ] **Step 1: Write the failing preset tests**

```python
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

def test_all_view_presets_have_expected_screen_axes(self):
    self.assertEqual(DEFAULT_VIEW_NAME, "Standard (oblique)")
    self.assertEqual(VIEW_NAMES, (DEFAULT_VIEW_NAME, "XY", "YX", "XZ", "ZX", "YZ", "ZY"))
    for name, (direction, up, right) in EXPECTED.items():
        actual_direction, actual_up = resolve_view(name)
        self.assertEqual(actual_direction, direction)
        self.assertEqual(actual_up, up)
        self.assertEqual(cross(actual_direction, actual_up), right)

def test_unknown_view_is_rejected(self):
    with self.assertRaisesRegex(ValueError, "Unknown view orientation"):
        resolve_view("perspective-ish")
```

- [ ] **Step 2: Run the core tests and confirm RED**

Run: `python -m unittest tests.test_model_view_3d_core -v`

Expected: import failure because `DEFAULT_VIEW_NAME`, `VIEW_NAMES`, and `resolve_view` do not exist.

- [ ] **Step 3: Implement the preset resolver**

```python
DEFAULT_VIEW_NAME = "Standard (oblique)"
VIEW_NAMES = (DEFAULT_VIEW_NAME, "XY", "YX", "XZ", "ZX", "YZ", "ZY")
VIEW_PRESETS = {
    "XY": ((0.0, 0.0, -1.0), (0.0, 1.0, 0.0)),
    "YX": ((0.0, 0.0, 1.0), (1.0, 0.0, 0.0)),
    "XZ": ((0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
    "ZX": ((0.0, -1.0, 0.0), (1.0, 0.0, 0.0)),
    "YZ": ((-1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
    "ZY": ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
}

def resolve_view(name):
    clean_name = str(name).strip()
    if clean_name == DEFAULT_VIEW_NAME:
        return (
            camera_direction(DEFAULT_CAMERA_POSITION, DEFAULT_CAMERA_TARGET),
            normalize_vector(DEFAULT_CAMERA_UP),
        )
    if clean_name not in VIEW_PRESETS:
        raise ValueError("Unknown view orientation: {0}".format(clean_name))
    direction, camera_up = VIEW_PRESETS[clean_name]
    return normalize_vector(direction), normalize_vector(camera_up)
```

- [ ] **Step 4: Run the core tests and confirm GREEN**

Run: `python -m unittest tests.test_model_view_3d_core -v`

Expected: all preset tests pass.

- [ ] **Step 5: Commit the core preset behavior**

```powershell
git add -- tests/test_model_view_3d_core.py 3D_model_view/model_view_3d_core.py
git commit -m "feat: add axis-aligned view presets"
```

### Task 2: Pass presets through kernel actions and profiles

**Files:**
- Modify: `tests/test_model_view_3d_kernel.py`
- Modify: `3D_model_view/model_view_3d_kernel.py`

- [ ] **Step 1: Write failing kernel tests**

```python
def test_colorbar_style_uses_arial_bold_17(self):
    viewport = FakeViewport()
    _set_colorbar_style(viewport)
    self.assertEqual(
        viewport.viewportAnnotationOptions.values,
        {"legendFont": "-*-arial-bold-r-normal-*-*-170-*-*-p-*-*-*"},
    )

def test_save_named_profile_uses_selected_view(self):
    with tempfile.TemporaryDirectory() as directory:
        saved = save_named_profile(
            "XY crop", 0.5, 0.5, view_name="XY",
            path=os.path.join(directory, "profiles.json"),
        )
    self.assertEqual(saved["camera_direction"], (0.0, 0.0, -1.0))
    self.assertEqual(saved["camera_up"], (0.0, 1.0, 0.0))
```

- [ ] **Step 2: Run kernel tests and confirm RED**

Run: `python -m unittest tests.test_model_view_3d_kernel -v`

Expected: font assertion fails at `160`, and `save_named_profile` rejects `view_name`.

- [ ] **Step 3: Implement kernel integration**

Import `DEFAULT_VIEW_NAME` and `resolve_view`, change `COLORBAR_FONT` to the
17 pt descriptor, add `view_name=DEFAULT_VIEW_NAME` to `apply_view`,
`save_named_profile`, and `dispatch_action`, and resolve the selected vectors
before changing the display group. For Save Profile, call:

```python
direction, camera_up = resolve_view(view_name)
profile = make_profile(
    name, x_max_ratio, y_min_ratio, direction, camera_up, fit_view
)
```

Apply and Recompute pass `view_name`; Load Profile continues to use the vectors
stored in the profile.

- [ ] **Step 4: Run kernel and complete tests**

Run: `python -m unittest discover -s tests -v`

Expected: all tests pass.

- [ ] **Step 5: Commit kernel integration**

```powershell
git add -- tests/test_model_view_3d_kernel.py 3D_model_view/model_view_3d_kernel.py
git commit -m "feat: apply selected view orientation"
```

### Task 3: Add the AFX dropdown and version metadata

**Files:**
- Create: `tests/test_model_view_3d_plugin_structure.py`
- Modify: `3D_model_view/model_view_3d_form.py`
- Modify: `3D_model_view/model_view_3d_db.py`
- Modify: `3D_model_view/model_view_3d_plugin.py`

- [ ] **Step 1: Write failing source-structure tests**

```python
def test_form_exposes_view_keyword(self):
    source = read_source("model_view_3d_form.py")
    self.assertIn('AFXStringKeyword(self.cmd, "view_name"', source)
    self.assertIn('"Standard (oblique)"', source)

def test_dialog_has_read_only_view_dropdown_and_all_presets(self):
    source = read_source("model_view_3d_db.py")
    self.assertIn("AFXComboBox", source)
    self.assertIn("setEditable(False)", source)
    for name in ("Standard (oblique)", "XY", "YX", "XZ", "ZX", "YZ", "ZY"):
        self.assertIn('appendItem(text="{0}")'.format(name), source)

def test_plugin_registers_version_2(self):
    self.assertIn('version="2.0.0"', read_source("model_view_3d_plugin.py"))
```

- [ ] **Step 2: Run structure tests and confirm RED**

Run: `python -m unittest tests.test_model_view_3d_plugin_structure -v`

Expected: assertions fail because the keyword, dropdown, and version 2 metadata are missing.

- [ ] **Step 3: Add form keyword and dialog dropdown**

Add in the form:

```python
self.viewNameKw = AFXStringKeyword(
    self.cmd, "view_name", True, "Standard (oblique)"
)
```

Add in the dialog before the crop controls:

```python
view_box = FXGroupBox(self, "View orientation", FRAME_GROOVE | LAYOUT_FILL_X)
view_combo = AFXComboBox(
    view_box, 24, 7, "Orientation:", form.viewNameKw, 0
)
view_combo.setEditable(False)
for name in ("Standard (oblique)", "XY", "YX", "XZ", "ZX", "YZ", "ZY"):
    view_combo.appendItem(text=name)
```

Change plugin registration to `version="2.0.0"` and describe the selectable
view presets.

- [ ] **Step 4: Run structure and complete tests**

Run: `python -m unittest discover -s tests -v`

Expected: all tests pass.

- [ ] **Step 5: Commit the AFX user interface**

```powershell
git add -- tests/test_model_view_3d_plugin_structure.py 3D_model_view/model_view_3d_form.py 3D_model_view/model_view_3d_db.py 3D_model_view/model_view_3d_plugin.py
git commit -m "feat: add view orientation dropdown"
```

### Task 4: Document and validate version 2.0.0

**Files:**
- Create: `CHANGELOG.md`
- Modify: `README.md`

- [ ] **Step 1: Expand README and changelog**

Add this view-control section to README:

```markdown
## View orientation

Choose `Standard (oblique)`, `XY`, `YX`, `XZ`, `ZX`, `YZ`, or `ZY`, then click
**Apply Standard View** or **Recompute Region**. The first letter is the
positive horizontal screen axis; the second is the positive vertical screen
axis. Choosing an item does not refresh the ODB until an action button is
pressed. Saved profiles retain their camera vectors, including profiles made
by version 1.0.0.

| View | Screen right | Screen up | Looking from |
|---|---|---|---|
| XY | +X | +Y | +Z |
| YX | +Y | +X | -Z |
| XZ | +X | +Z | -Y |
| ZX | +Z | +X | +Y |
| YZ | +Y | +Z | +X |
| ZY | +Z | +Y | -X |

Every applied view uses Arial Bold 17 for the complete colorbar. Result
variables, invariants, steps, and frames remain controlled by Abaqus/CAE.
```

Create `CHANGELOG.md` with:

```markdown
# Changelog

## 2.0.0

- Added a view-orientation dropdown with Standard, XY, YX, XZ, ZX, YZ, and ZY.
- Added deterministic engineering-axis camera directions for six plane views.
- Increased the complete colorbar font to Arial Bold 17.
- Preserved version 1 profile compatibility and native Abaqus result controls.
- Added system-Python and Abaqus-2024-Python regression tests.

## 1.0.0

- Initial mesh-independent crop, repeatable oblique view, and profile support.
```

- [ ] **Step 2: Run both Python environments and diff checks**

Run: `python -m unittest discover -s tests -v`

Run: `abq2024 python -m unittest discover -s tests -v`

Run: `git diff --check`

Expected: both suites pass and the diff check prints no errors.

- [ ] **Step 3: Commit documentation**

```powershell
git add -- README.md CHANGELOG.md
git commit -m "docs: describe version 2 view controls"
```

### Task 5: Install and publish version 2.0.0

**Files:**
- Update installed legacy plugin: `C:/Users/Dell/abaqus_plugins/wei204_view/`
- Publish repository: `Flyme-wang/3D_model_view`

- [ ] **Step 1: Port the tested feature to the installed Wei204 View modules**

In `wei204_view_core.py`, add the exact `DEFAULT_VIEW_NAME`, `VIEW_NAMES`,
`VIEW_PRESETS`, and `resolve_view` implementation from Task 1. In
`wei204_view_kernel.py`, use:

```python
COLORBAR_FONT = "-*-arial-bold-r-normal-*-*-170-*-*-p-*-*-*"

def apply_view(
    use_active=True,
    odb_path="",
    x_max_ratio=0.5,
    y_min_ratio=0.5,
    view_name=DEFAULT_VIEW_NAME,
    direction=None,
    camera_up=None,
    fit_view=True,
):
    if direction is None or camera_up is None:
        preset_direction, preset_up = resolve_view(view_name)
        direction = preset_direction if direction is None else direction
        camera_up = preset_up if camera_up is None else camera_up
```

Add this exact form keyword to `wei204_view_form.py`:

```python
self.viewNameKw = AFXStringKeyword(
    self.cmd, "view_name", True, "Standard (oblique)"
)
```

Add this dropdown to `wei204_view_db.py`:

```python
view_box = FXGroupBox(self, "View orientation", FRAME_GROOVE | LAYOUT_FILL_X)
view_combo = AFXComboBox(
    view_box, 24, 7, "Orientation:", form.viewNameKw, 0
)
view_combo.setEditable(False)
for name in ("Standard (oblique)", "XY", "YX", "XZ", "ZX", "YZ", "ZY"):
    view_combo.appendItem(text=name)
```

Set the installed registration version to `2.0.0`. Do not edit or copy `.pyc`
files; Abaqus recreates them after restart.

- [ ] **Step 2: Verify installed source behavior**

Run Abaqus-independent tests against the installed core and compare the
installed preset/font definitions with the repository implementation.

- [ ] **Step 3: Push and create the version 2 pull request**

Push `codex/v2-view-presets`, create a ready-for-review PR targeting `main`, and
include features, compatibility, and both validation commands in its body.

- [ ] **Step 4: Merge and supersede the earlier PR**

Merge the version 2 PR after its checks pass, close PR #1 with a note that it is
superseded by version 2, and update the local `main` branch from `origin/main`.

- [ ] **Step 5: Tag and release**

Create annotated tag `v2.0.0` on merged `main`, push the tag, and create a
GitHub Release whose notes summarize the new dropdown, six plane views, 17 pt
colorbar, backward compatibility, and validation.
