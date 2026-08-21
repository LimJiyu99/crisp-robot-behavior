"""Deterministic full-body and body-following camera helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

import mujoco
import numpy as np


@dataclass(frozen=True)
class CameraSpec:
    """A free-camera specification compatible with ``mujoco.MjvCamera``."""

    azimuth: float = 180.0
    elevation: float = -15.0
    distance_multiplier: float = 1.5
    minimum_distance: float = 0.5
    lookat: tuple[float, float, float] | None = None

    @classmethod
    def from_mapping(cls, values: Mapping[str, object] | None, default: "CameraSpec") -> "CameraSpec":
        """Build a specification from a partial YAML-compatible mapping."""

        if values is None:
            return default
        lookat_value = values.get("lookat", default.lookat)
        lookat: tuple[float, float, float] | None
        if lookat_value is None:
            lookat = None
        elif isinstance(lookat_value, Sequence) and len(lookat_value) == 3:
            lookat = tuple(float(value) for value in lookat_value)
        else:
            raise ValueError("Camera 'lookat' must contain exactly three numeric values.")
        return cls(
            azimuth=float(values.get("azimuth", default.azimuth)),
            elevation=float(values.get("elevation", default.elevation)),
            distance_multiplier=float(values.get("distance_multiplier", default.distance_multiplier)),
            minimum_distance=float(values.get("minimum_distance", default.minimum_distance)),
            lookat=lookat,
        )


DEFAULT_FULL_CAMERA = CameraSpec()
DEFAULT_ZOOM_CAMERA = CameraSpec(azimuth=135.0, elevation=-10.0, distance_multiplier=0.65)


def _scene_center_and_extent(model: mujoco.MjModel, data: mujoco.MjData | None = None) -> tuple[np.ndarray, float]:
    """Return a center and scale estimate from the current scene geometry."""

    if data is not None and model.ngeom:
        positions = np.asarray(data.geom_xpos, dtype=float)
        finite_positions = positions[np.all(np.isfinite(positions), axis=1)]
        if len(finite_positions):
            minimum = finite_positions.min(axis=0)
            maximum = finite_positions.max(axis=0)
            return (minimum + maximum) / 2.0, max(float(np.linalg.norm(maximum - minimum)), 1e-3)

    center = np.asarray(model.stat.center, dtype=float).copy()
    extent = max(float(model.stat.extent), 1e-3)
    return center, extent


def make_camera(
    model: mujoco.MjModel,
    spec: CameraSpec,
    target: np.ndarray | None = None,
    *,
    data: mujoco.MjData | None = None,
) -> mujoco.MjvCamera:
    """Create a MuJoCo free camera for the current scene or a supplied body target."""

    center, extent = _scene_center_and_extent(model, data)
    camera = mujoco.MjvCamera()
    mujoco.mjv_defaultFreeCamera(model, camera)
    if spec.lookat is not None:
        lookat = np.asarray(spec.lookat, dtype=float)
    elif target is not None:
        lookat = np.asarray(target, dtype=float)
    else:
        lookat = center
    camera.lookat[:] = lookat
    camera.distance = max(spec.minimum_distance, extent * spec.distance_multiplier)
    camera.azimuth = spec.azimuth
    camera.elevation = spec.elevation
    return camera


def camera_for_joint_body(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    joint_id: int | None,
    spec: CameraSpec = DEFAULT_ZOOM_CAMERA,
) -> mujoco.MjvCamera:
    """Aim a zoom camera at the body carrying ``joint_id`` or fall back to full body."""

    if joint_id is None or not 0 <= joint_id < model.njnt:
        return make_camera(model, spec, data=data)
    body_id = int(model.jnt_bodyid[joint_id])
    target = np.asarray(data.xpos[body_id], dtype=float).copy()
    return make_camera(model, spec, target=target, data=data)
