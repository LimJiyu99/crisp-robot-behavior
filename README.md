# CRISP: The Robot's Inner Critic

> **ICRA 2026** · *The Robot's Inner Critic: Self-Refinement of Social Behaviors through VLM-based Replanning*

**[Project Page](https://limjiyu99.github.io/inner-critic/)** · **[Paper (arXiv)](https://arxiv.org/abs/2603.20164)**

CRISP (*Critique-and-Replan for Interactive Social Presence*) enables a robot
to inspect its own social behavior with a vision-language model (VLM), then
iteratively refine the behavior toward more natural and context-appropriate
motion.

## Research idea

In the full CRISP research pipeline, a robot structural description provides
the information needed to produce and improve social behavior: the system
identifies controllable joints and their constraints, creates visual
joint-range references, forms behavior and joint-control proposals, and
evaluates simulated motion with a VLM-based social critic. The resulting
feedback guides iterative refinement through reward-based search.

```text
Robot structure → joint constraints + visual references → behavior and joint controls
       → simulated motion + visual log → VLM critique → reward-based refinement
```

The paper's central contributions are:

- A cross-platform social-behavior framework grounded in a robot's structural
  file rather than a platform-specific robot API.
- Visual joint-range references and full/zoomed motion logs that support
  generation and critique of fine-grained joint motion.
- Iterative VLM-based critique and reward-based refinement for improving the
  social appropriateness and naturalness of generated behavior.

See [the conceptual pipeline](docs/pipeline_overview.md) for the full
research-system diagram.

## What you can run in this release

This repository provides reusable, local MuJoCo utilities around the CRISP
workflow. After supplying your own compatible XML/MJCF robot asset, you can:

- Inspect joint and actuator metadata, limits, and MuJoCo addresses; export
  the result as JSON.
- Render negative/default/positive joint range-of-motion views in full-body
  and zoomed camera views.
- Run declared numeric target-pose, piecewise, sinusoidal, YAML/JSON, or CSV
  trajectories; record state logs and an FPS-controlled MP4.
- Select completion or zero-angular-velocity keyframes and write paired
  full-body/zoomed images with JSON metadata.
- Run a standalone, seeded Reward-based Adaptive Search (RAS) demonstration
  with externally supplied numeric rewards.

The example commands map directly to these capabilities:

```bash
python examples/inspect_robot.py --config configs/example_robot.yaml
python examples/visualize_joint_range.py --config configs/example_robot.yaml --target YOUR_ACTUATOR_OR_JOINT
python examples/run_predefined_motion.py --config configs/example_robot.yaml
python examples/extract_motion_keyframes.py --config configs/example_robot.yaml --target YOUR_DIRECT_JOINT_ACTUATOR
python examples/run_ras_demo.py
```

## Requirements and installation

Use Python 3.9+ and MuJoCo 3.2+. Rendering examples require a working
off-screen OpenGL backend; configure MuJoCo for your platform if a headless
environment does not expose one.

```bash
git clone https://github.com/LimJiyu99/crisp-robot-behavior.git
cd crisp-robot-behavior
python -m pip install -e ".[dev]"
```

## Robot assets and outputs

No third-party research robot model is bundled here; tests use a minimal
synthetic MJCF fixture. Obtain an XML/MJCF model and all of its
dependencies under terms that permit your intended use, then edit
`configs/example_robot.yaml` so `model_path` points to its scene file. Paths
are relative to the configuration file. Replace the placeholder actuator names
in `trajectory` and `keyframes`, or use the inspector output to determine them.

Outputs are created beneath `output_dir` in the config:

- `metadata.json`: joint/actuator names, addresses, joint ranges, and control
  ranges.
- `joint_ranges/<target>/`: six ROM images and an image manifest.
- `predefined_motion/trajectory_run.json` and an MP4 recording.
- `keyframes/frames/`: full-body/zoomed image pairs and `keyframes.json`.

MuJoCo Menagerie and other third-party robot assets have their own licenses;
this repository does not redistribute them.

## Scope of this repository

This repository contains reusable MuJoCo utilities for simulation,
visualization, visual logging, and numeric search around CRISP. It does not
include the end-to-end LLM/VLM components for behavior generation, joint-code
generation, motion evaluation, or automatic replanning, nor prompt templates,
API integration, ablation code, or human-study data.

The LLM/VLM-facing components are described in the pipeline overview.

## Documentation

- [Pipeline overview](docs/pipeline_overview.md): conceptual CRISP architecture.
- [Implementation notes](docs/IMPLEMENTATION_NOTES.md): behavior of the public
  MuJoCo utilities.

## Citation

```bibtex
@inproceedings{lim2026crisp,
  title={The Robot's Inner Critic: Self-Refinement of Social Behaviors through VLM-based Replanning},
  author={Lim, Jiyu and Yoon, Youngwoo and Park, Kwanghyun},
  booktitle={IEEE International Conference on Robotics and Automation (ICRA)},
  year={2026}
}
```

## Tests

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q
```

The test suite uses a one-joint MJCF test fixture. The rendering/video
integration test skips with an explicit reason if the current machine has no
usable off-screen MuJoCo renderer. Disabling plugin autoload avoids unrelated
pytest plugins installed by environments such as ROS 2 from interfering with
this suite.
