# 3D Model View 2.0 View Presets Design

## Goal

Release version 2.0.0 of the Abaqus/CAE 2024 plugin with a 17 pt bold
colorbar and a dropdown for one oblique and six axis-aligned view presets.
The plugin must continue to crop independently of element labels and leave
Abaqus' native result-variable controls unchanged.

## User interface

Add a `View orientation` read-only dropdown to the plugin dialog. Its items,
in order, are:

1. `Standard (oblique)` (default)
2. `XY`
3. `YX`
4. `XZ`
5. `ZX`
6. `YZ`
7. `ZY`

Selecting an item does not immediately refresh the ODB. This prevents an
expensive display-group rebuild while the user is browsing choices. The
selection is applied by `Apply Standard View` or `Recompute Region`.

## View convention

The first letter is the positive horizontal screen axis and the second letter
is the positive vertical screen axis. Camera direction is defined from camera
position toward the model target.

| Preset | Screen right | Screen up | Camera direction |
|---|---:|---:|---:|
| XY | +X | +Y | -Z |
| YX | +Y | +X | +Z |
| XZ | +X | +Z | +Y |
| ZX | +Z | +X | -Y |
| YZ | +Y | +Z | -X |
| ZY | +Z | +Y | +X |

`Standard (oblique)` keeps the existing camera direction and up vector.

## Architecture and data flow

`model_view_3d_core.py` owns the preset names and their normalized direction
and up vectors. It exposes a resolver that validates a requested name and
returns vectors without importing Abaqus.

`model_view_3d_form.py` adds an `AFXStringKeyword` named `view_name`, defaulting
to `Standard (oblique)`. `model_view_3d_db.py` binds a read-only `AFXComboBox`
to that keyword and populates the seven items.

`model_view_3d_kernel.py` accepts `view_name` in `dispatch_action` and
`apply_view`:

- Apply and Recompute resolve and apply the selected preset.
- Save Profile resolves the selected preset and stores its direction/up
  vectors through the existing profile format.
- Load Profile applies the direction/up vectors already stored in the profile.
- Restore Full Model changes element visibility and fit only; it does not
  change the selected or current camera orientation.

The existing profile schema remains version 1 because it already stores
camera vectors. Old profiles and old scripted calls remain compatible. Calls
that omit `view_name` use `Standard (oblique)`.

## Colorbar

Change the complete viewport legend/colorbar font to Arial Bold 17 using the
Abaqus XLFD descriptor:

```text
-*-arial-bold-r-normal-*-*-170-*-*-p-*-*-*
```

The style continues to apply through the shared `apply_view` path. Field
output, invariant, step, and frame selection remain native Abaqus behavior.

## Validation and errors

An unknown preset raises `ValueError` before modifying the viewport. Unit
tests cover every preset vector and verify the screen-right relation
`camera_direction x camera_up`. Additional tests cover the font descriptor,
GUI keyword/dropdown wiring, default backward-compatible behavior, and plugin
registration version.

The test suite runs with both the system Python and `abq2024 python`. Source
diff checks must be clean before publishing.

## Documentation and release

- Update plugin registration to version `2.0.0`.
- Expand README features, usage, preset table, and compatibility notes.
- Add `CHANGELOG.md` with version 2.0.0 changes.
- Publish a version 2 pull request containing the previous unmerged font work
  and the new version 2 features; close PR #1 as superseded.
- Merge the approved version 2 pull request into `main`.
- Create annotated tag `v2.0.0` on the merged `main` commit and publish a
  GitHub Release with user-facing feature and validation notes.

No CAE model, ODB, input file, or analysis result is modified by this work.
