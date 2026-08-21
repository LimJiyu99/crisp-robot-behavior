"""Execute predefined actuator trajectories and record simulation state."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

import mujoco
import numpy as np

from .model_loader import ModelSession, reset_simulation
from .trajectory import PredefinedTrajectory


@dataclass(frozen=True)
class StateSample:
    """A serializable MuJoCo state sample recorded during a trajectory."""

    index: int
    timestamp: float
    qpos: list[float]
    qvel: list[float]
    ctrl: list[float]


@dataclass(frozen=True)
class TrajectoryRun:
    """State history from a complete predefined trajectory execution."""

    timestep: float
    duration: float
    samples: list[StateSample]

    def to_dict(self) -> dict[str, object]:
        """Return JSON-serializable run metadata and state history."""

        return asdict(self)


FrameCallback = Callable[[mujoco.MjData, float], None]


def _actuator_ids(model: mujoco.MjModel, trajectory: PredefinedTrajectory) -> dict[str, int]:
    names: set[str] = set()
    if trajectory.actuator:
        names.add(trajectory.actuator)
    for point in trajectory.points:
        names.update(point.controls)
    ids: dict[str, int] = {}
    missing: list[str] = []
    for name in sorted(names):
        actuator_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, name)
        if actuator_id < 0:
            missing.append(name)
        else:
            ids[name] = int(actuator_id)
    if missing:
        raise ValueError(
            "Unknown trajectory actuator(s): " + ", ".join(missing) + ". Run inspect_robot.py to list valid names."
        )
    return ids


def _apply_controls(data: mujoco.MjData, model: mujoco.MjModel, ids: dict[str, int], controls: dict[str, float]) -> None:
    for name, value in controls.items():
        actuator_id = ids[name]
        if bool(model.actuator_ctrllimited[actuator_id]):
            low, high = model.actuator_ctrlrange[actuator_id]
            value = float(np.clip(value, low, high))
        data.ctrl[actuator_id] = value


def _sample(data: mujoco.MjData, index: int) -> StateSample:
    return StateSample(
        index=index,
        timestamp=float(data.time),
        qpos=[float(value) for value in data.qpos],
        qvel=[float(value) for value in data.qvel],
        ctrl=[float(value) for value in data.ctrl],
    )


def run_trajectory(
    session: ModelSession,
    trajectory: PredefinedTrajectory,
    *,
    sample_rate_hz: float | None = None,
    frame_callback: FrameCallback | None = None,
) -> TrajectoryRun:
    """Reset, execute, and state-log a predefined trajectory.

    Controls are resolved only by declared actuator name and clipped to MuJoCo
    control limits.  No code strings are interpreted or executed.
    """

    if trajectory.duration <= 0:
        raise ValueError("Trajectory duration must be positive.")
    if sample_rate_hz is not None and sample_rate_hz <= 0:
        raise ValueError("sample_rate_hz must be positive when provided.")
    model, data = session.model, session.data
    ids = _actuator_ids(model, trajectory)
    reset_simulation(session)
    samples = [_sample(data, 0)]
    next_sample_time = 0.0 if sample_rate_hz is None else 1.0 / sample_rate_hz
    if frame_callback is not None:
        frame_callback(data, float(data.time))

    while data.time < trajectory.duration:
        _apply_controls(data, model, ids, trajectory.control_at(float(data.time)))
        mujoco.mj_step(model, data)
        if frame_callback is not None and data.time + 1e-12 < trajectory.duration:
            frame_callback(data, float(data.time))
        should_sample = sample_rate_hz is None or data.time + 1e-12 >= next_sample_time
        if should_sample:
            samples.append(_sample(data, len(samples)))
            if sample_rate_hz is not None:
                next_sample_time += 1.0 / sample_rate_hz

    return TrajectoryRun(timestep=float(model.opt.timestep), duration=float(data.time), samples=samples)


def save_trajectory_run(run: TrajectoryRun, output_path: str | Path) -> Path:
    """Write a complete trajectory state log as JSON."""

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(run.to_dict(), indent=2), encoding="utf-8")
    return path
