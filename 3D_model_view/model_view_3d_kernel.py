"""Abaqus session adapter for the 3D Model View plugin."""

from __future__ import division, print_function

import os

try:
    from .model_view_3d_core import (
        BUILTIN_PROFILE_NAME,
        DEFAULT_VIEW_NAME,
        default_profile,
        default_profile_path,
        load_profiles,
        make_profile,
        normalize_vector,
        resolve_view,
        save_profile,
        select_upper_left,
        validate_ratios,
    )
except (ImportError, ValueError):
    from model_view_3d_core import (
        BUILTIN_PROFILE_NAME,
        DEFAULT_VIEW_NAME,
        default_profile,
        default_profile_path,
        load_profiles,
        make_profile,
        normalize_vector,
        resolve_view,
        save_profile,
        select_upper_left,
        validate_ratios,
    )


_SELECTION_CACHE = {}
COLORBAR_FONT = "-*-arial-bold-r-normal-*-*-170-*-*-p-*-*-*"


def get_displayed_odb(viewport):
    displayed = getattr(viewport, "displayedObject", None)
    if displayed is None or not hasattr(displayed, "rootAssembly") or not hasattr(displayed, "steps"):
        raise ValueError("The current viewport does not display an ODB.")
    return displayed


def _normalized_path(path):
    return os.path.normcase(os.path.abspath(os.path.normpath(path)))


def find_open_odb(open_odbs, requested_path):
    requested = _normalized_path(requested_path)
    for key, odb in open_odbs.items():
        candidates = [key, getattr(odb, "path", ""), getattr(odb, "name", "")]
        for candidate in candidates:
            if candidate and _normalized_path(candidate) == requested:
                return odb
    return None


def build_meshes(odb):
    instances = getattr(getattr(odb, "rootAssembly", None), "instances", {})
    meshes = {}
    for instance_name, instance in instances.items():
        nodes = {
            node.label: tuple(float(value) for value in node.coordinates)
            for node in instance.nodes
        }
        elements = tuple(
            (element.label, tuple(element.connectivity)) for element in instance.elements
        )
        if nodes and elements:
            meshes[instance_name] = {"nodes": nodes, "elements": elements}
    if not meshes:
        raise ValueError("The ODB contains no meshed part instances.")
    return meshes


def cache_key(odb, x_max_ratio, y_min_ratio):
    x_ratio, y_ratio = validate_ratios(x_max_ratio, y_min_ratio)
    return id(odb), x_ratio, y_ratio


def compute_label_groups(odb, x_max_ratio, y_min_ratio):
    key = cache_key(odb, x_max_ratio, y_min_ratio)
    cached = _SELECTION_CACHE.get(key)
    if cached is not None:
        return cached
    meshes = build_meshes(odb)
    selected, bounds = select_upper_left(meshes, x_max_ratio, y_min_ratio)
    if not selected:
        raise ValueError("The crop contains no elements.")
    selected_groups = tuple(
        (instance_name, tuple(labels))
        for instance_name, labels in sorted(selected.items())
    )
    complete_groups = tuple(
        (
            instance_name,
            tuple(element_label for element_label, _ in mesh["elements"]),
        )
        for instance_name, mesh in sorted(meshes.items())
    )
    value = selected_groups, complete_groups, bounds
    _SELECTION_CACHE[key] = value
    return value


def _abaqus_api():
    from abaqus import session
    from abaqusConstants import CONTOURS_ON_DEF
    import displayGroupOdbToolset as dgo

    return session, dgo, CONTOURS_ON_DEF


def _current_viewport(session_object, create_if_missing=False):
    viewports = session_object.viewports
    if viewports:
        name = getattr(session_object, "currentViewportName", "")
        if name in viewports:
            return viewports[name]
        return viewports[list(viewports.keys())[0]]
    if not create_if_missing:
        raise ValueError("No Abaqus viewport is available.")
    return session_object.Viewport(name="3D Model View")


def resolve_odb(use_active=True, odb_path="", session_object=None):
    if session_object is None:
        session_object, _, _ = _abaqus_api()
    viewport = _current_viewport(session_object, create_if_missing=not use_active)
    if use_active:
        return viewport, get_displayed_odb(viewport)
    path = os.path.abspath(os.path.expanduser(str(odb_path).strip()))
    if not path.lower().endswith(".odb"):
        raise ValueError("Select a valid .odb file.")
    if not os.path.isfile(path):
        raise ValueError("ODB file does not exist: {0}".format(path))
    odb = find_open_odb(session_object.odbs, path)
    if odb is None:
        odb = session_object.openOdb(name=path, readOnly=True)
    viewport.setValues(displayedObject=odb)
    return viewport, odb


def _xyz_bounds(odb):
    coordinates = [
        tuple(float(value) for value in node.coordinates)
        for instance in odb.rootAssembly.instances.values()
        for node in instance.nodes
    ]
    if not coordinates:
        raise ValueError("The ODB contains no nodes.")
    return tuple(
        value
        for index in range(3)
        for value in (
            min(point[index] for point in coordinates),
            max(point[index] for point in coordinates),
        )
    )


def _set_camera(viewport, odb, direction, camera_up, fit_view=True):
    xmin, xmax, ymin, ymax, zmin, zmax = _xyz_bounds(odb)
    target = (
        0.5 * (xmin + xmax),
        0.5 * (ymin + ymax),
        0.5 * (zmin + zmax),
    )
    direction = normalize_vector(direction)
    camera_up = normalize_vector(camera_up)
    diagonal = max(
        ((xmax - xmin) ** 2 + (ymax - ymin) ** 2 + (zmax - zmin) ** 2) ** 0.5,
        1.0,
    )
    position = tuple(target[index] - direction[index] * 2.0 * diagonal for index in range(3))
    viewport.view.setValues(
        cameraPosition=position,
        cameraTarget=target,
        cameraUpVector=camera_up,
    )
    if fit_view:
        viewport.view.fitView()


def _set_colorbar_style(viewport):
    """Set the complete viewport legend/colorbar text to Arial Bold 17 pt."""
    viewport.viewportAnnotationOptions.setValues(legendFont=COLORBAR_FONT)


def apply_view(
    use_active=True,
    odb_path="",
    x_max_ratio=0.5,
    y_min_ratio=0.5,
    direction=None,
    camera_up=None,
    fit_view=True,
    view_name=DEFAULT_VIEW_NAME,
):
    session_object, dgo, contours_on_def = _abaqus_api()
    viewport, odb = resolve_odb(use_active, odb_path, session_object)
    preset_direction, preset_up = resolve_view(view_name)
    direction = preset_direction if direction is None else direction
    camera_up = preset_up if camera_up is None else camera_up
    selected, _, bounds = compute_label_groups(odb, x_max_ratio, y_min_ratio)
    leaf = dgo.LeafFromModelElemLabels(elementLabels=selected)
    viewport.odbDisplay.displayGroup.replace(leaf=leaf)
    try:
        viewport.odbDisplay.display.setValues(plotState=(contours_on_def,))
    except Exception:
        pass
    _set_colorbar_style(viewport)
    _set_camera(viewport, odb, direction, camera_up, fit_view)
    message = "3D Model View applied to {0}: {1} elements retained.".format(
        getattr(odb, "name", getattr(odb, "path", "active ODB")),
        sum(len(labels) for _, labels in selected),
    )
    print(message)
    return {"message": message, "bounds": bounds, "selected": selected}


def restore_full(use_active=True, odb_path=""):
    session_object, dgo, _ = _abaqus_api()
    viewport, odb = resolve_odb(use_active, odb_path, session_object)
    _, complete, _ = compute_label_groups(odb, 0.5, 0.5)
    leaf = dgo.LeafFromModelElemLabels(elementLabels=complete)
    viewport.odbDisplay.displayGroup.replace(leaf=leaf)
    viewport.view.fitView()
    message = "3D Model View restored all {0} elements.".format(
        sum(len(labels) for _, labels in complete)
    )
    print(message)
    return message


def profile_names(path=None):
    path = default_profile_path() if path is None else path
    return tuple(sorted(load_profiles(path).keys()))


def get_profile(name=BUILTIN_PROFILE_NAME, path=None):
    path = default_profile_path() if path is None else path
    profiles = load_profiles(path)
    if name not in profiles:
        raise ValueError("Unknown profile: {0}".format(name))
    return profiles[name]


def save_named_profile(
    name,
    x_max_ratio,
    y_min_ratio,
    direction=None,
    camera_up=None,
    fit_view=True,
    overwrite=False,
    path=None,
    view_name=DEFAULT_VIEW_NAME,
):
    preset_direction, preset_up = resolve_view(view_name)
    profile = make_profile(
        name,
        x_max_ratio,
        y_min_ratio,
        preset_direction if direction is None else direction,
        preset_up if camera_up is None else camera_up,
        fit_view,
    )
    path = default_profile_path() if path is None else path
    return save_profile(path, profile, overwrite=overwrite)


def apply_profile(name=BUILTIN_PROFILE_NAME, use_active=True, odb_path=""):
    profile = get_profile(name)
    return apply_view(
        use_active=use_active,
        odb_path=odb_path,
        x_max_ratio=profile["x_max_ratio"],
        y_min_ratio=profile["y_min_ratio"],
        direction=profile["camera_direction"],
        camera_up=profile["camera_up"],
        fit_view=profile["fit_view"],
    )


def dispatch_action(
    action="apply",
    use_active=True,
    odb_path="",
    x_max_ratio=0.5,
    y_min_ratio=0.5,
    profile_name=BUILTIN_PROFILE_NAME,
    view_name=DEFAULT_VIEW_NAME,
):
    action = str(action).strip().lower()
    allowed = ("apply", "recompute", "restore", "save", "load")
    if action not in allowed:
        raise ValueError("Unknown action: {0}".format(action))
    if action in ("apply", "recompute"):
        return apply_view(
            use_active=bool(use_active),
            odb_path=odb_path,
            x_max_ratio=x_max_ratio,
            y_min_ratio=y_min_ratio,
            view_name=view_name,
        )
    if action == "restore":
        return restore_full(use_active=bool(use_active), odb_path=odb_path)
    if action == "save":
        saved = save_named_profile(
            profile_name,
            x_max_ratio,
            y_min_ratio,
            view_name=view_name,
        )
        message = "3D Model View profile saved: {0}".format(saved["name"])
        print(message)
        return message
    return apply_profile(
        name=profile_name,
        use_active=bool(use_active),
        odb_path=odb_path,
    )
