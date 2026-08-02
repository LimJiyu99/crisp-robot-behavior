"""Range-of-motion rendering for one named actuator or one named joint."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import mujoco
import numpy as np

from .camera import DEFAULT_FULL_CAMERA, DEFAULT_ZOOM_CAMERA, CameraSpec, camera_for_joint_body, make_camera
from .joint_inspector import actuator_joint_id
from .model_loader import ModelSession, reset_simulation
from .renderer import render_rgb, save_rgb_image


@dataclass(frozen=True)
class RomState:
    """One selected range-of-motion state and its output image paths."""

    label: str
    value: float
    full_image: str
    zoom_image: str


@dataclass(frozen=True)
class RomVisualization:
    """JSON-serializable manifest for a three-state ROM visualization."""

    target: str
    target_kind: str
    value_source: str
    lower_limit: float
    upper_limit: float
    default_value: float
    range_fraction: float
    states: list[RomState]

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serializable manifest."""

        return asdict(self)


def safe_range_values(lower: float, upper: float, default: float, fraction: float = 0.5) -> dict[str, float]:
    """Select negative/default/positive values inside a safe allowed range.

    The paper's visualization uses samples at 50% of the distance from the
    simulator default to each limit.  The original notebook implementation
    used ``0.5 * min`` and ``0.5 * max`` for zero defaults; this generalizes
    that rule to nonzero default states.
    """

    if lower > upper:
        raise ValueError(f"Invalid range: lower limit {lower} exceeds upper limit {upper}.")
    if not 0.0 < fraction <= 1.0:
        raise ValueError(f"range_fraction must be in (0, 1], received {fraction}.")
    clipped_default = float(np.clip(default, lower, upper))
    return {
        "negative": float(clipped_default - fraction * (clipped_default - lower)),
        "default": clipped_default,
        "positive": float(clipped_default + fraction * (upper - clipped_default)),
    }


def _find_target(model: mujoco.MjModel, target: str) -> tuple[str, int, int | None]:
    actuator_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, target)
    if actuator_id >= 0:
        return "actuator", int(actuator_id), actuator_joint_id(model, int(actuator_id))
    joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, target)
    if joint_id >= 0:
        return "joint", int(joint_id), int(joint_id)
    raise ValueError(
        f"'{target}' is neither an actuator nor a joint in this model. "
        "Run examples/inspect_robot.py to list available names."
    )


def _joint_range(model: mujoco.MjModel, joint_id: int) -> tuple[float, float]:
    joint_type = int(model.jnt_type[joint_id])
    supported = {int(mujoco.mjtJoint.mjJNT_HINGE), int(mujoco.mjtJoint.mjJNT_SLIDE)}
    if joint_type not in supported:
        raise ValueError(
            "Direct joint range visualization supports one-degree-of-freedom hinge or slide joints only."
        )
    if not bool(model.jnt_limited[joint_id]):
        raise ValueError("The selected joint has no finite joint range; select a limited actuator instead.")
    low, high = (float(value) for value in model.jnt_range[joint_id])
    return low, high


def _limits_for_target(
    session: ModelSession, target_kind: str, target_id: int, joint_id: int | None
) -> tuple[float, float, float, str]:
    model, data = session.model, session.data
    if target_kind == "joint":
        low, high = _joint_range(model, target_id)
        return low, high, float(data.qpos[model.jnt_qposadr[target_id]]), "joint_range"

    if bool(model.actuator_ctrllimited[target_id]):
        low, high = (float(value) for value in model.actuator_ctrlrange[target_id])
        return low, high, float(data.ctrl[target_id]), "ctrl_range"
    if joint_id is not None:
        low, high = _joint_range(model, joint_id)
        return low, high, float(data.ctrl[target_id]), "joint_range_fallback"
    raise ValueError(
        "The selected actuator has neither a finite ctrl range nor a direct limited joint transmission."
    )


def _apply_state(
    session: ModelSession, target_kind: str, target_id: int, value: float, settling_steps: int
) -> None:
    reset_simulation(session)
    model, data = session.model, session.data
    if target_kind == "joint":
        data.qpos[int(model.jnt_qposadr[target_id])] = value
        mujoco.mj_forward(model, data)
        return
    data.ctrl[target_id] = value
    for _ in range(settling_steps):
        mujoco.mj_step(model, data)
    mujoco.mj_forward(model, data)


def visualize_range_of_motion(
    session: ModelSession,
    renderer: mujoco.Renderer,
    target: str,
    output_dir: str | Path,
    *,
    full_camera: CameraSpec = DEFAULT_FULL_CAMERA,
    zoom_camera: CameraSpec = DEFAULT_ZOOM_CAMERA,
    range_fraction: float = 0.5,
    settling_steps: int = 200,
) -> RomVisualization:
    """Render negative/default/positive full-body and zoomed-in images.

    ``target`` resolves to an actuator first, then to a joint.  Actuators use
    finite control limits when available; otherwise their directly transmitted
    limited joint range is used.  Joint targets modify qpos directly, while
    actuator targets are settled through simulation steps.
    """

    if settling_steps < 0:
        raise ValueError("settling_steps cannot be negative.")
    target_kind, target_id, joint_id = _find_target(session.model, target)
    reset_simulation(session)
    low, high, default, value_source = _limits_for_target(session, target_kind, target_id, joint_id)
    values = safe_range_values(low, high, default, range_fraction)

    root = Path(output_dir) / target
    root.mkdir(parents=True, exist_ok=True)
    states: list[RomState] = []
    try:
        for label, value in values.items():
            _apply_state(session, target_kind, target_id, value, settling_steps)
            full = render_rgb(renderer, session.data, make_camera(session.model, full_camera))
            zoom = render_rgb(
                renderer,
                session.data,
                camera_for_joint_body(session.model, session.data, joint_id, zoom_camera),
            )
            full_path = save_rgb_image(full, root / f"{label}_full.png")
            zoom_path = save_rgb_image(zoom, root / f"{label}_zoom.png")
            states.append(
                RomState(
                    label=label,
                    value=value,
                    full_image=str(full_path),
                    zoom_image=str(zoom_path),
                )
            )
    finally:
        reset_simulation(session)

    result = RomVisualization(
        target=target,
        target_kind=target_kind,
        value_source=value_source,
        lower_limit=low,
        upper_limit=high,
        default_value=default,
        range_fraction=range_fraction,
        states=states,
    )
    (root / "metadata.json").write_text(json.dumps(result.to_dict(), indent=2), encoding="utf-8")
    return result
