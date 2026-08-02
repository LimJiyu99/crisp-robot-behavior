"""Render negative/default/positive full and zoom views for one model target."""

from __future__ import annotations

import argparse
from pathlib import Path

from crisp_utils.camera import DEFAULT_FULL_CAMERA, DEFAULT_ZOOM_CAMERA, CameraSpec
from crisp_utils.config import load_config
from crisp_utils.joint_visualizer import visualize_range_of_motion
from crisp_utils.model_loader import create_renderer, load_model


def main() -> None:
    """Run a configured ROM visualization."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="Path to a robot YAML configuration.")
    parser.add_argument("--target", help="Actuator or joint name; overrides visualization.target.")
    args = parser.parse_args()
    config = load_config(args.config)
    visualization = config.get("visualization", {})
    target = args.target or visualization.get("target")
    if not isinstance(target, str) or target.startswith("replace_"):
        raise ValueError("Provide --target or set visualization.target to an actuator or joint name.")
    render = config.get("render", {})
    camera = config.get("camera", {})
    session = load_model(config["model_path"])
    renderer = create_renderer(session, int(render.get("width", 640)), int(render.get("height", 480)))
    try:
        result = visualize_range_of_motion(
            session,
            renderer,
            target,
            Path(config["output_dir"]) / "joint_ranges",
            full_camera=CameraSpec.from_mapping(camera.get("full"), DEFAULT_FULL_CAMERA),
            zoom_camera=CameraSpec.from_mapping(camera.get("zoom"), DEFAULT_ZOOM_CAMERA),
            range_fraction=float(visualization.get("range_fraction", 0.5)),
            settling_steps=int(visualization.get("settling_steps", 200)),
        )
    finally:
        renderer.close()
    print(f"Saved {len(result.states)} ROM states in {Path(config['output_dir']) / 'joint_ranges' / target}")


if __name__ == "__main__":
    main()
