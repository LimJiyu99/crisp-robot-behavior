"""Run a predefined trajectory and save dual-view target-pose or motion keyframes."""

from __future__ import annotations

import argparse
from pathlib import Path

import mujoco

from crisp_utils.camera import DEFAULT_FULL_CAMERA, DEFAULT_ZOOM_CAMERA, CameraSpec
from crisp_utils.config import load_config
from crisp_utils.dual_view_logger import log_dual_view_keyframes
from crisp_utils.joint_inspector import actuator_joint_id
from crisp_utils.keyframe_extractor import continuous_motion_keyframes, target_pose_completion
from crisp_utils.model_loader import create_renderer, load_model
from crisp_utils.trajectory import load_trajectory, trajectory_from_mapping
from crisp_utils.trajectory_runner import run_trajectory


def _velocity_index(model: mujoco.MjModel, target: str) -> int:
    """Resolve a named direct actuator/joint to its qvel address."""

    actuator_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, target)
    joint_id = actuator_joint_id(model, int(actuator_id)) if actuator_id >= 0 else None
    if joint_id is None:
        joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, target)
    if joint_id < 0:
        raise ValueError("Keyframe tracking requires a named direct joint actuator or joint.")
    return int(model.jnt_dofadr[joint_id])


def main() -> None:
    """Extract visual log keyframes from a configured or file-based trajectory."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="Path to a robot YAML configuration.")
    parser.add_argument("--trajectory", help="Optional YAML, JSON, or CSV trajectory file.")
    parser.add_argument("--target", help="Tracked actuator/joint; overrides keyframes.tracked_actuator.")
    args = parser.parse_args()
    config = load_config(args.config)
    trajectory = load_trajectory(args.trajectory) if args.trajectory else trajectory_from_mapping(config["trajectory"])
    keyframe_config = config.get("keyframes", {})
    target = args.target or keyframe_config.get("tracked_actuator")
    if not isinstance(target, str) or target.startswith("replace_"):
        raise ValueError("Provide --target or set keyframes.tracked_actuator.")
    session = load_model(config["model_path"])
    run = run_trajectory(session, trajectory, sample_rate_hz=float(config.get("trajectory", {}).get("sample_rate_hz", 60)))
    if trajectory.kind == "target_pose":
        selection = target_pose_completion(run.samples)
    else:
        selection = continuous_motion_keyframes(
            run.samples,
            _velocity_index(session.model, target),
            velocity_epsilon=float(keyframe_config.get("velocity_epsilon", 1e-3)),
            minimum_interval_s=float(keyframe_config.get("minimum_interval_s", 0.2)),
            similarity_threshold=float(keyframe_config.get("similarity_threshold", 0.01)),
        )
    render_config = config.get("render", {})
    renderer = create_renderer(session, int(render_config.get("width", 640)), int(render_config.get("height", 480)))
    try:
        logged = log_dual_view_keyframes(
            session,
            renderer,
            run.samples,
            selection,
            target,
            Path(config["output_dir"]) / "keyframes",
            full_camera=CameraSpec.from_mapping(config.get("camera", {}).get("full"), DEFAULT_FULL_CAMERA),
            zoom_camera=CameraSpec.from_mapping(config.get("camera", {}).get("zoom"), DEFAULT_ZOOM_CAMERA),
        )
    finally:
        renderer.close()
    print(f"Saved {len(logged)} dual-view keyframes to {Path(config['output_dir']) / 'keyframes'}")


if __name__ == "__main__":
    main()
