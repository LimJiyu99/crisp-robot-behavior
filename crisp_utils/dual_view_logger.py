"""Save selected keyframes with full-body and joint-centered views."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence

import mujoco

from .camera import DEFAULT_FULL_CAMERA, DEFAULT_ZOOM_CAMERA, CameraSpec, camera_for_joint_body, make_camera
from .joint_inspector import actuator_joint_id
from .keyframe_extractor import KeyframeSelection
from .model_loader import ModelSession, reset_simulation
from .renderer import render_rgb, save_rgb_image
from .trajectory_runner import StateSample


@dataclass(frozen=True)
class LoggedKeyframe:
    """A saved full/zoom image pair and its selection metadata."""

    sample_index: int
    timestamp: float
    reason: str
    full_image: str
    zoom_image: str


def _resolve_joint_for_target(model: mujoco.MjModel, target: str) -> int | None:
    actuator_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, target)
    if actuator_id >= 0:
        return actuator_joint_id(model, int(actuator_id))
    joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, target)
    if joint_id >= 0:
        return int(joint_id)
    raise ValueError(f"'{target}' is not a model actuator or joint.")


def _restore_sample(session: ModelSession, sample: StateSample) -> None:
    model, data = session.model, session.data
    if len(sample.qpos) != model.nq or len(sample.qvel) != model.nv or len(sample.ctrl) != model.nu:
        raise ValueError("Recorded sample dimensions do not match the supplied MuJoCo model.")
    data.qpos[:] = sample.qpos
    data.qvel[:] = sample.qvel
    data.ctrl[:] = sample.ctrl
    data.time = sample.timestamp
    mujoco.mj_forward(model, data)


def log_dual_view_keyframes(
    session: ModelSession,
    renderer: mujoco.Renderer,
    samples: Sequence[StateSample],
    selection: KeyframeSelection,
    target: str,
    output_dir: str | Path,
    *,
    full_camera: CameraSpec = DEFAULT_FULL_CAMERA,
    zoom_camera: CameraSpec = DEFAULT_ZOOM_CAMERA,
) -> list[LoggedKeyframe]:
    """Restore selected states, save full and zoom images, and write metadata JSON."""

    by_sample_index = {sample.index: sample for sample in samples}
    joint_id = _resolve_joint_for_target(session.model, target)
    root = Path(output_dir)
    frames_dir = root / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    logged: list[LoggedKeyframe] = []
    try:
        for order, keyframe in enumerate(selection.keyframes):
            sample = by_sample_index.get(keyframe.sample_index)
            if sample is None:
                raise ValueError(f"Keyframe references missing sample index {keyframe.sample_index}.")
            _restore_sample(session, sample)
            full = render_rgb(renderer, session.data, make_camera(session.model, full_camera, data=session.data))
            zoom = render_rgb(
                renderer,
                session.data,
                camera_for_joint_body(session.model, session.data, joint_id, zoom_camera),
            )
            full_path = save_rgb_image(full, frames_dir / f"keyframe_{order:03d}_full.png")
            zoom_path = save_rgb_image(zoom, frames_dir / f"keyframe_{order:03d}_zoom.png")
            logged.append(
                LoggedKeyframe(
                    sample_index=keyframe.sample_index,
                    timestamp=keyframe.timestamp,
                    reason=keyframe.reason,
                    full_image=str(full_path),
                    zoom_image=str(zoom_path),
                )
            )
    finally:
        reset_simulation(session)

    metadata = {
        "target": target,
        "selection": selection.to_dict(),
        "keyframes": [asdict(entry) for entry in logged],
    }
    (root / "keyframes.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return logged
