# CRISP public utilities

Reference utilities accompanying *The Robot's Inner Critic: Self-Refinement of
Social Behaviors through VLM-Based Replanning* (Jiyu Lim, Youngwoo Yoon, and
Kwanghyun Park, ICRA 2026).

> This repository provides a partial reference implementation of selected simulation, visualization, visual logging, and search components used in CRISP. It does not include the complete LLM/VLM prompting, behavior generation, motion evaluation, or iterative replanning pipeline.

## Scope

CRISP analyzes a robot model, uses visual references while forming joint-level
motion, and uses visual logs during refinement. This release contains only the
reusable, local MuJoCo utilities around that process:

- XML/MJCF loading, reset, timestep reporting, and off-screen rendering
- joint and actuator metadata inspection with JSON export
- negative/default/positive joint range-of-motion images in full and zoom views
- declared target-pose, piecewise, sinusoidal, JSON/YAML, and CSV trajectories
- state recording and FPS-controlled MP4 recording
- target-pose and zero-angular-velocity keyframe selection with dual-view logs
- standalone, seeded Reward-based Adaptive Search (RAS)

It intentionally does **not** contain Robot Behavior Generator, Joint Code
Generator, VLM Motion Evaluator, error-step localization, refinement-proposal
generation, automatic replanning, prompt templates, few-shot examples, API
integration, ablation code, or human-study data. In particular, no actual
research prompt is included.

See [docs/pipeline_overview.md](docs/pipeline_overview.md) for the conceptual
CRISP architecture and [docs/SOURCE_MAPPING.md](docs/SOURCE_MAPPING.md) for
the source-to-release boundary.

## Requirements and installation

Use Python 3.9+ and MuJoCo 3.2+ (the utilities were checked against the local
MuJoCo 3.3.0 installation during development). An off-screen OpenGL backend is
also required for the rendering examples; configure MuJoCo for your platform
when a headless environment does not expose one.

```bash
cd crisp_public_release
python -m pip install -e ".[dev]"
```

## Robot assets

No robot asset is bundled here. Obtain an XML/MJCF model and all of its
dependencies under terms that permit your intended use, then edit
`configs/example_robot.yaml` so `model_path` points to its scene file. Paths
are relative to the configuration file, not hard-coded absolute paths. Also
replace the placeholder actuator names in `trajectory` and `keyframes`, or pass
them on the command line after using the inspector.

MuJoCo Menagerie and other third-party assets observed in the source workspace
have their own per-asset licenses; this release does not redistribute them.

## Examples

After editing the example configuration for your local model:

```bash
python examples/inspect_robot.py --config configs/example_robot.yaml
python examples/visualize_joint_range.py --config configs/example_robot.yaml --target YOUR_ACTUATOR_OR_JOINT
python examples/run_predefined_motion.py --config configs/example_robot.yaml
python examples/extract_motion_keyframes.py --config configs/example_robot.yaml --target YOUR_DIRECT_JOINT_ACTUATOR
python examples/run_ras_demo.py
```

`run_predefined_motion.py` also accepts `--trajectory path/to/trajectory.yaml`
(or JSON/CSV). A trajectory file contains declared numeric controls only; this
release never executes code stored in a trajectory file. CSV needs a `timestamp`
or `time` column, with other columns named after actuators.

Outputs are created beneath `output_dir` in the config:

- `metadata.json`: joint, actuator, qpos/dof address, joint range, and ctrl range
- `joint_ranges/<target>/`: six ROM images and an image manifest
- `predefined_motion/trajectory_run.json` and an MP4 recording
- `keyframes/frames/`: full-body/zoomed image pairs and `keyframes.json`

## Paper correspondence

| Paper component | Public utility |
| --- | --- |
| Robot Structure Analyzer (model facts) | `model_loader.py`, `joint_inspector.py` |
| Joint Motion Visualizer | `joint_visualizer.py`, `camera.py`, `renderer.py` |
| Simulation visual evidence | `trajectory.py`, `trajectory_runner.py`, `video_recorder.py` |
| Keyframe-based Visual Logger | `keyframe_extractor.py`, `dual_view_logger.py` |
| Behavior Refiner's numeric RAS portion | `ras.py` |

The LLM/VLM-facing portions of the corresponding paper sections are described
only conceptually in the documentation and are not executable here.

## Citation

```bibtex
@inproceedings{lim2026crisp,
  title={The Robot's Inner Critic: Self-Refinement of Social Behaviors through VLM-Based Replanning},
  author={Lim, Jiyu and Yoon, Youngwoo and Park, Kwanghyun},
  booktitle={IEEE International Conference on Robotics and Automation (ICRA)},
  year={2026}
}
```

## Tests

```bash
pytest
```

The test suite uses a newly authored one-joint MJCF test fixture, not a copied
robot asset. The rendering/video integration test skips with an explicit reason
if the current machine has no usable off-screen MuJoCo renderer. In an
environment with unrelated globally installed pytest plugins, use
`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest` to isolate this suite.
