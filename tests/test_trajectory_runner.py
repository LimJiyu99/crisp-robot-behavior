"""Renderer-independent execution and state-log tests for predefined trajectories."""

from __future__ import annotations

import json
from pathlib import Path

from crisp_utils.model_loader import load_model
from crisp_utils.trajectory import sinusoidal_trajectory, target_pose
from crisp_utils.trajectory_runner import run_trajectory, save_trajectory_run


ASSET = Path(__file__).parent / "assets" / "minimal_arm.xml"


def test_predefined_trajectory_runs_and_clips_controls(tmp_path: Path) -> None:
    """A declared trajectory steps MuJoCo, records qpos/qvel/ctrl, and clips ctrl."""

    session = load_model(ASSET)
    run = run_trajectory(
        session,
        sinusoidal_trajectory("hinge_position", amplitude=2.0, frequency_hz=2.0, duration=0.2),
        sample_rate_hz=100.0,
    )
    assert run.duration >= 0.2
    assert len(run.samples) >= 2
    assert all(-1.0 <= sample.ctrl[0] <= 1.0 for sample in run.samples)
    saved = save_trajectory_run(run, tmp_path / "trajectory_run.json")
    assert json.loads(saved.read_text(encoding="utf-8"))["samples"]

    pose_run = run_trajectory(session, target_pose({"hinge_position": 0.5}, duration=0.05))
    assert pose_run.samples[-1].ctrl[0] == 0.5


def test_frame_callback_uses_times_before_the_trajectory_end() -> None:
    """A fixed-FPS encoder receives no duplicate frame at the terminal sample."""

    session = load_model(ASSET)
    capture_times: list[float] = []
    run = run_trajectory(
        session,
        target_pose({"hinge_position": 0.5}, duration=0.05),
        frame_callback=lambda _data, time_s: capture_times.append(time_s),
    )
    assert run.duration == 0.05
    assert capture_times == [0.0, 0.01, 0.02, 0.03, 0.04]
