"""Abaqus-independent geometry helpers for the 3D Model View plugin."""

from __future__ import division

import math
import json
import os


PROFILE_SCHEMA_VERSION = 1
BUILTIN_PROFILE_NAME = "3D Model View Upper Left Quarter"

# Default camera orientation. These values define a repeatable, oblique
# top-front viewpoint that works well for layered 3D geomechanical models.
# They can be overridden per-profile via the saved profile mechanism.
DEFAULT_CAMERA_POSITION = (540.152, -48.8842, 236.981)
DEFAULT_CAMERA_TARGET = (77.445, 321.428, 65.2092)
DEFAULT_CAMERA_UP = (-0.0429903, 0.375695, 0.925746)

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


def validate_ratios(x_max_ratio, y_min_ratio):
    try:
        x_ratio = float(x_max_ratio)
        y_ratio = float(y_min_ratio)
    except (TypeError, ValueError):
        raise ValueError("Crop ratios must be numeric values between 0 and 1.")
    if not 0.0 <= x_ratio <= 1.0 or not 0.0 <= y_ratio <= 1.0:
        raise ValueError("Crop ratios must be between 0 and 1.")
    return x_ratio, y_ratio


def compute_global_xy_bounds(meshes):
    coordinates = [
        coordinates
        for mesh in meshes.values()
        for coordinates in mesh["nodes"].values()
    ]
    if not coordinates:
        raise ValueError("The ODB contains no nodes.")
    xs = [coordinates[0] for coordinates in coordinates]
    ys = [coordinates[1] for coordinates in coordinates]
    return min(xs), max(xs), min(ys), max(ys)


def element_centroid(connectivity, node_coordinates):
    if not connectivity:
        raise ValueError("An element has no connectivity.")
    points = [node_coordinates[label] for label in connectivity]
    count = float(len(points))
    return tuple(sum(point[index] for point in points) / count for index in range(3))


def select_upper_left(meshes, x_max_ratio, y_min_ratio):
    x_ratio, y_ratio = validate_ratios(x_max_ratio, y_min_ratio)
    bounds = compute_global_xy_bounds(meshes)
    xmin, xmax, ymin, ymax = bounds
    x_cut = xmin + x_ratio * (xmax - xmin)
    y_cut = ymin + y_ratio * (ymax - ymin)
    selected = {}
    for instance_name, mesh in meshes.items():
        node_coordinates = mesh["nodes"]
        labels = []
        for element_label, connectivity in mesh["elements"]:
            x_value, y_value, _ = element_centroid(connectivity, node_coordinates)
            if x_value <= x_cut and y_value >= y_cut:
                labels.append(element_label)
        if labels:
            selected[instance_name] = tuple(labels)
    return selected, bounds


def normalize_vector(vector):
    values = tuple(float(value) for value in vector)
    length = math.sqrt(sum(value * value for value in values))
    if length == 0.0:
        raise ValueError("Cannot normalize a zero vector.")
    return tuple(value / length for value in values)


def camera_direction(camera_position, camera_target):
    return normalize_vector(
        tuple(target - position for position, target in zip(camera_position, camera_target))
    )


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


def make_profile(
    name,
    x_max_ratio,
    y_min_ratio,
    direction,
    camera_up,
    fit_view=True,
):
    clean_name = str(name).strip()
    if not clean_name:
        raise ValueError("Profile name cannot be empty.")
    x_ratio, y_ratio = validate_ratios(x_max_ratio, y_min_ratio)
    return {
        "name": clean_name,
        "x_max_ratio": x_ratio,
        "y_min_ratio": y_ratio,
        "camera_direction": normalize_vector(direction),
        "camera_up": normalize_vector(camera_up),
        "fit_view": bool(fit_view),
    }


def default_profile():
    return make_profile(
        BUILTIN_PROFILE_NAME,
        0.5,
        0.5,
        camera_direction(DEFAULT_CAMERA_POSITION, DEFAULT_CAMERA_TARGET),
        DEFAULT_CAMERA_UP,
        True,
    )


def _profile_from_json(value):
    if not isinstance(value, dict):
        raise ValueError("Each profile must be a JSON object.")
    try:
        return make_profile(
            value["name"],
            value["x_max_ratio"],
            value["y_min_ratio"],
            value["camera_direction"],
            value["camera_up"],
            value.get("fit_view", True),
        )
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Invalid profile definition: {0}".format(error))


def load_profiles(path):
    profiles = {BUILTIN_PROFILE_NAME: default_profile()}
    if not os.path.exists(path):
        return profiles
    try:
        with open(path, "r", encoding="utf-8") as handle:
            document = json.load(handle)
    except (OSError, ValueError) as error:
        raise ValueError("Could not read profile file: {0}".format(error))
    if not isinstance(document, dict) or document.get("schema_version") != PROFILE_SCHEMA_VERSION:
        raise ValueError("Unsupported or missing profile schema version.")
    stored_profiles = document.get("profiles", [])
    if not isinstance(stored_profiles, list):
        raise ValueError("Profile file 'profiles' value must be a list.")
    for value in stored_profiles:
        profile = _profile_from_json(value)
        name = profile["name"]
        if name == BUILTIN_PROFILE_NAME:
            raise ValueError("The built-in profile cannot be overwritten.")
        if name in profiles:
            raise ValueError("Duplicate profile name: {0}".format(name))
        profiles[name] = profile
    return profiles


def save_profile(path, profile, overwrite=False):
    clean_profile = _profile_from_json(profile)
    name = clean_profile["name"]
    if name == BUILTIN_PROFILE_NAME:
        raise ValueError("The built-in profile cannot be overwritten.")
    profiles = load_profiles(path)
    if name in profiles and not overwrite:
        raise ValueError("Duplicate profile name: {0}".format(name))
    profiles[name] = clean_profile
    directory = os.path.dirname(os.path.abspath(path))
    if not os.path.isdir(directory):
        os.makedirs(directory)
    user_profiles = [
        value
        for profile_name, value in sorted(profiles.items())
        if profile_name != BUILTIN_PROFILE_NAME
    ]
    document = {
        "schema_version": PROFILE_SCHEMA_VERSION,
        "profiles": user_profiles,
    }
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(document, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return clean_profile


def default_profile_path(environment=None):
    environment = os.environ if environment is None else environment
    base = environment.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, "3DModelView", "profiles.json")
