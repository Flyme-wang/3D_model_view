# 3D Model View — Abaqus/CAE Plugin

A lightweight Abaqus/CAE plugin that applies a **mesh-independent XY crop** and a **repeatable camera orientation** to any open ODB, giving you a consistent, publication-ready viewpoint every time.

> **Compatibility:** Abaqus/CAE **2024 and later** (tested on 2024).

---

## ✨ Features

- **Mesh-independent cropping** — elements are classified by their centroid against the global XY bounding box, so the crop stays stable across remeshing and adaptive mesh refinement.
- **One-click standard view** — apply a fixed oblique top-front camera orientation with automatic view fitting.
- **Deformed-shape contour mode** — automatically switches the viewport to `CONTOURS_ON_DEF` so results are shown on the deformed configuration.
- **Readable colorbar** — applies Arial Bold 16 to the complete colorbar (variable information, units, and tick labels).
- **Named profiles** — save and reload custom crop ratios and camera directions to `%APPDATA%\3DModelView\profiles.json`.
- **Non-destructive** — never opens a `.cae`, modifies the model, writes to the ODB, or submits a job. Reuses the active ODB when possible.

---

## 📦 Installation

1. Copy the `3D_model_view` folder into your Abaqus plugins directory:

   ```text
   C:\Users\<YourUser>\abaqus_plugins\3D_model_view
   ```

2. Restart Abaqus/CAE 2024.

3. In the **Visualization** module, open:

   ```text
   Plug-ins → 3D Model View
   ```

---

## 🚀 Usage

### Use the active ODB (recommended)

1. Display the ODB you want to inspect in any viewport.
2. Open `Plug-ins → 3D Model View`.
3. Keep **Use active ODB (recommended)** checked.
4. Click **Apply Standard View**.

### Open a different ODB

1. Uncheck **Use active ODB (recommended)**.
2. Click **Browse...** and select an existing `.odb` file.
3. Click **Apply Standard View**.

If the path already exists in `session.odbs`, the plugin reuses the open object; otherwise it opens the file read-only.

---

## ✂️ Default Crop Rule

The plugin computes the global XY bounding box of all instance nodes and retains:

```text
X ≤ Xmin + 0.50 × (Xmax − Xmin)
Y ≥ Ymin + 0.50 × (Ymax − Ymin)
Z : no restriction
```

Elements are classified by **centroid**, so elements straddling the cut plane are kept. After remeshing, click **Recompute Region** to recalculate against the new mesh — no stale element labels are reused.

You can adjust the two ratios and save them as a named profile.

---

## 🔘 Buttons

| Button | Action |
|---|---|
| **Apply Standard View** | Apply current ratios, the fixed viewing direction, and auto-fit. |
| **Recompute Region** | Recalculate the display group against the current ODB mesh. |
| **Restore Full Model** | Restore all elements of the current ODB and fit the view. |
| **Save Profile** | Save the current ratios under the entered profile name (built-in profile cannot be overwritten). |
| **Load Profile** | Load and apply a saved profile by name. |

Applying the standard view, recomputing the crop, or loading a profile sets the
complete colorbar to **Arial Bold 16**. Result variables still use Abaqus/CAE's
native Field Output dropdown and are not changed by the plugin.

---

## 🔍 Result Inspection

The plugin does **not** set stress, strain, or damage variables, and does **not** fix the Step, Frame, or invariant. After applying the view, continue using the native Abaqus/CAE **Result** menu, **Field Output** toolbar, and frame controls to inspect `S`, `LE`, `PEEQ`, `DAMAGET`, `DAMAGEC`, `POR`, etc.

---

## 🖼️ Screenshots

| Before (full model) | After (3D Model View applied) |
|---|---|
| ![before](images/before_full_model.png) | ![after](images/after_standard_view.png) |

*Plugin dialog:*

![dialog](images/plugin_dialog.png)

---

## ⚠️ Limitations

- The "upper-left" corner is defined in **model coordinates**, not screen pixels.
- Multi-instance models use a single global XY bounding box.
- Elements crossing the cut plane are decided by their centroid.
- The first pass over a large ODB traverses all nodes and elements and may take a moment; identical ratios within the same CAE session use an in-memory cache.
- Targeted at Abaqus/CAE **2024+**; the generic `abaqus` command on your system may point to another version — confirm 2024 is launched.

---

## 🗑️ Uninstall

Close Abaqus/CAE, then delete:

```text
C:\Users\<YourUser>\abaqus_plugins\3D_model_view
```

To also remove saved profiles, delete `%APPDATA%\3DModelView`.

---

## 📁 Project Structure

```text
3D_model_view/
├── 3D_model_view/
│   ├── __init__.py
│   ├── model_view_3d_core.py      # Abaqus-independent geometry helpers
│   ├── model_view_3d_kernel.py    # Abaqus session adapter (apply_view, restore, profiles)
│   ├── model_view_3d_db.py        # AFX data dialog
│   ├── model_view_3d_form.py      # AFX form
│   └── model_view_3d_plugin.py    # Plugin registration
├── images/
│   ├── before_full_model.png
│   ├── after_standard_view.png
│   └── plugin_dialog.png
└── README.md
```

---

## 📄 License

MIT License.
