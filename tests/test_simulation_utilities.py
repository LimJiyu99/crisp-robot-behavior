"""Integration test for rendering, trajectory execution, video, and visual logging."""

from __future__ import annotations

from pathlib import Path

import pytest

from crisp_utils.camera import DEFAULT_FULL_CAMERA, make_camera
from crisp_utils.dual_view_logger import log_dual_view_keyframes
from crisp_utils.keyframe_extractor import continuous_motion_keyframes
from crisp_utils.joint_visualizer import visualize_range_of_motion
from crisp_utils.model_loader import ModelLoadError, create_renderer, load_model
from crisp_utils.renderer import render_rgb
from crisp_utils.trajectory import sinusoidal_trajectory
from crisp_utils.trajectory_runner import run_trajectory, save_trajectory_run
from crisp_utils.video_recorder import VideoRecorder


ASSET = Path(__file__).parent / "assets" / "minimal_arm.xml"


def test_public_simulation_visualization_and_logging(tmp_path: Path) -> None:
    """Exercise image pairs, state logging, MP4 recording, and dual-view keyframes."""

    session = load_model(ASSET)
    try:
        renderer = create_renderer(session, width=160, height=120)
    except ModelLoadError as exc:
        pytest.skip(f"Off-screen MuJoCo rendering is unavailable in this environment: {exc}")
    try:
        rom = visualize_range_of_motion(session, renderer, "hinge_position", tmp_path / "rom", settling_steps=10)
        assert len(rom.states) == 3
        assert all(Path(state.full_image).is_file() and Path(state.zoom_image).is_file() for state in rom.states)

        trajectory = sinusoidal_trajectory("hinge_position", amplitude=0.4, frequency_hz=2.0, duration=0.8)
        camera = make_camera(session.model, DEFAULT_FULL_CAMERA, data=session.data)
        video_path = tmp_path / "motion.mp4"
        with VideoRecorder(video_path, fps=20) as recorder:
            run = run_trajectory(
                session,
                trajectory,
                sample_rate_hz=100,
                frame_callback=lambda data, time_s: recorder.capture_if_due(time_s, render_rgb(renderer, data, camera)),
            )
        assert video_path.is_file()
        assert recorder.frame_count > 0
        assert save_trajectory_run(run, tmp_path / "run.json").is_file()
        selection = continuous_motion_keyframes(run.samples, velocity_index=0, minimum_interval_s=0.05)
        logged = log_dual_view_keyframes(session, renderer, run.samples, selection, "hinge_position", tmp_path / "keyframes")
        assert logged
        assert (tmp_path / "keyframes" / "keyframes.json").is_file()
        assert all(Path(item.full_image).is_file() and Path(item.zoom_image).is_file() for item in logged)
    finally:
        renderer.close()
