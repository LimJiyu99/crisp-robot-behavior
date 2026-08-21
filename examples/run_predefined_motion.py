"""Run a declared trajectory, save state history, and record a full-body MP4."""

from __future__ import annotations

import argparse
from pathlib import Path

from crisp_utils.camera import DEFAULT_FULL_CAMERA, CameraSpec, make_camera
from crisp_utils.config import load_config
from crisp_utils.model_loader import create_renderer, load_model
from crisp_utils.renderer import render_rgb
from crisp_utils.trajectory import load_trajectory, trajectory_from_mapping
from crisp_utils.trajectory_runner import run_trajectory, save_trajectory_run
from crisp_utils.video_recorder import VideoRecorder


def main() -> None:
    """Execute a trajectory from configuration or a standalone trajectory file."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="Path to a robot YAML configuration.")
    parser.add_argument("--trajectory", help="Optional YAML, JSON, or CSV trajectory file.")
    args = parser.parse_args()
    config = load_config(args.config)
    trajectory = load_trajectory(args.trajectory) if args.trajectory else trajectory_from_mapping(config["trajectory"])
    session = load_model(config["model_path"])
    output_dir = Path(config["output_dir"]) / "predefined_motion"
    render_config = config.get("render", {})
    full_camera = CameraSpec.from_mapping(config.get("camera", {}).get("full"), DEFAULT_FULL_CAMERA)
    renderer = create_renderer(session, int(render_config.get("width", 640)), int(render_config.get("height", 480)))
    video_config = config.get("video", {})
    video_path = output_dir / str(video_config.get("filename", "predefined_motion.mp4"))
    camera = make_camera(session.model, full_camera, data=session.data)
    try:
        with VideoRecorder(video_path, float(video_config.get("fps", 30))) as video:
            def capture(data, time_s: float) -> None:  # type: ignore[no-untyped-def]
                video.capture_if_due(time_s, render_rgb(renderer, data, camera))

            run = run_trajectory(
                session,
                trajectory,
                sample_rate_hz=float(config.get("trajectory", {}).get("sample_rate_hz", 60.0)),
                frame_callback=capture,
            )
    finally:
        renderer.close()
    print(f"Saved state log: {save_trajectory_run(run, output_dir / 'trajectory_run.json')}")
    print(f"Saved video ({video.frame_count} frames): {video_path}")


if __name__ == "__main__":
    main()
