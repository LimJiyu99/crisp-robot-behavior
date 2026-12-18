---
venue: ICRA
year: 2026
repo: LimJiyu99__crisp-robot-behavior
url: https://github.com/LimJiyu99/crisp-robot-behavior
commit: b5e2ece
paper: "The Robot’s Inner Critic: Self-Refinement of Social Behaviors through VLM-based Replanning"
languages: Python
ros: none
upstream_docker: none
replication_files: Dockerfile, docker/run_demo.sh, docker/g1_wave.yaml, docker/check_outputs.py
base_image: python:3.11-slim-bookworm
gpu_required: "no"
data: downloaded Unitree G1 model from MuJoCo Menagerie (pinned commit, ~38 MB sparse checkout)
demo: pytest, then joint metadata, ROM full/zoom references, a right-arm wave trajectory with MP4, keyframe visual log and RAS on a fixed-base Unitree G1 (OSMesa)
run_command: docker build -t osrr/limjiyu99__crisp-robot-behavior:demo . && docker run --rm --cpus=3 -e NVIDIA_VISIBLE_DEVICES=void --name osrr_crisp osrr/limjiyu99__crisp-robot-behavior:demo
result: partial
result_detail: "All released MuJoCo utilities ran on the G1 (pytest 9 passed; 2x6 ROM images; 241-sample 4 s wave, 120-frame MP4; 5 zero-velocity keyframes at the wave turning points; RAS widths 0.9/0.24, stop at reward 8.2); the VLM critique/replanning pipeline and study data are not released, so no paper result can be reproduced"
fixes: robot model not bundled -> Menagerie unitree_g1 at pinned commit; fixed-base copy of g1.xml (freejoint and 'stand' keyframe removed, else model load fails with 'keyframe 0 invalid qpos size'); OSMesa for headless rendering; demo config with G1 actuator names
image_size: 726 MB
build_minutes: 2
work_minutes: 45
date: "2026-12-18"
---

## Summary

CRISP generates social robot behaviors with LLM/VLM modules, renders the motion
in MuJoCo, lets a VLM critique keyframe images, and refines joint values with
Reward-based Adaptive Search (RAS). The public repository contains only the
MuJoCo-side utilities (structure analyzer, range-of-motion visual references,
trajectory runner with MP4, keyframe dual-view logger, standalone RAS); the
README states that the LLM/VLM components, prompts, ablation code and
human-study data are not included, and no robot model is bundled. The Docker
image downloads the Unitree G1 (one of the paper's robots) from MuJoCo
Menagerie and runs every released utility on it, headless on CPU. Everything
works, but the paper's method (VLM critique and replanning) and its results
cannot be run, so the result is `partial`.

## Repository

- Python package `crisp_utils/` (mujoco>=3.2, numpy, Pillow, PyYAML, imageio-ffmpeg), 5 example scripts, 9 pytest tests using a one-joint synthetic MJCF.
- `configs/example_robot.yaml` is a placeholder (model path and actuator names to fill in).
- No Dockerfile, no ROS, no neural networks, no API client code.

## Steps

1. Read README, `docs/pipeline_overview.md`, `docs/IMPLEMENTATION_NOTES.md` and the examples.
2. Robot asset: sparse-cloned MuJoCo Menagerie at `c78175e250ba36b0c131b8886bdce64eb77bb22a`, `unitree_g1` (BSD-3-Clause). Its actuators are already `<position>` actuators (kp 500), so the trajectories command joint angles. The model has a freejoint, so the humanoid would fall during a 4 s simulation; the Dockerfile makes `g1_fixed_base.xml` with `sed` (freejoint removed) and `scene_fixed_base.xml` that includes it.
3. `Dockerfile`: python:3.11-slim-bookworm, `libosmesa6`, pinned mujoco 3.3.0, numpy 2.2.6, Pillow 11.3.0, PyYAML 6.0.2, imageio 2.37.0, imageio-ffmpeg 0.6.0, PyOpenGL 3.1.9, pytest 8.4.2; `MUJOCO_GL=osmesa`; non-root `USER crisp`. Pure-Python install, nothing compiled (the 3-job limit had nothing to apply to); every container was run with `--cpus=3 -e NVIDIA_VISIBLE_DEVICES=void`.
4. `docker/g1_wave.yaml`: ROM target `right_shoulder_roll_joint` (also `right_elbow_joint` via `--target`), a piecewise "greeting wave" (raise right arm, bend elbow, swing shoulder roll -1.7 <-> -1.1 rad three times, 4 s), keyframes tracked on the shoulder roll. `docker/run_demo.sh` copies it to the output directory, runs pytest and the five examples, then `docker/check_outputs.py` checks the files.
5. First run: every G1 step failed at model load:
   `ValueError: Error: keyframe 0: invalid qpos size, expected length 29 / Element name 'stand'` (the Menagerie keyframe includes the 7 freejoint coordinates). Fix: also delete the `<keyframe>` block in the fixed-base copy.
6. Second run: all steps passed (6.5-7 min on 3 CPUs; almost all of it is the video step, because `run_predefined_motion.py` renders a frame at every 2 ms physics step (2000 OSMesa renders) and `VideoRecorder` keeps only those due at 30 fps; that is upstream behaviour, not changed).
7. Final run with the default command as the non-root user (output in a `mktemp` directory): PASS in 7m07s.

## Result

```
[demo] === pytest (synthetic one-joint fixture) ===
9 passed, 18 warnings in 2.76s
[demo] === Robot Structure Analyzer: joint metadata ===
Saved metadata: /out/g1/metadata.json
[demo] === ROM visual references: right_shoulder_roll_joint ===
Saved 3 ROM states in /out/g1/joint_ranges/right_shoulder_roll_joint
[demo] === ROM visual references: right_elbow_joint ===
Saved 3 ROM states in /out/g1/joint_ranges/right_elbow_joint
[demo] === Predefined motion (wave) + MP4 ===
Saved state log: /out/g1/predefined_motion/trajectory_run.json
Saved video (120 frames): /out/g1/predefined_motion/predefined_motion.mp4
[demo] === Keyframe-based visual logger ===
Saved 5 dual-view keyframes to /out/g1/keyframes
[demo] === Reward-based Adaptive Search (RAS) ===
(iteration 1) best 0.1 reward 4.0 -> search_width 0.90 (beta*0.6)
(iteration 2) best 0.369 reward 6.2 -> search_width 0.24 (alpha*0.6)
(iteration 3) best 0.155 reward 8.2 -> terminated (reward >= 8)
[demo] === output check ===
metadata.json: top-level keys ['actuators', 'joints', 'timestep']
joint_ranges/right_shoulder_roll_joint: 6 images
joint_ranges/right_elbow_joint: 6 images
trajectory_run.json: 241 samples over 4.002 s (dt=0.002)
predefined_motion.mp4: 112954 bytes
keyframes.json: 5 keyframes, 10 images   (t = 1.518, 2.034, 2.534, 3.034, 3.534 s, zero_angular_velocity)
[demo] RESULT: PASS
```

(RAS lines summarised from the JSON printed by `run_ras_demo.py`.) The
keyframes fall at the turning points of the wave, as intended by the
zero-angular-velocity rule. ROM and keyframe images were inspected: the G1 is
rendered with its right arm at the expected poses in full and zoomed views.
The RAS widths follow the example's defaults in `crisp_utils/ras.py`
(sigma_base 0.6, alpha 0.4, beta 1.5, threshold 8), which
`docs/IMPLEMENTATION_NOTES.md` describes as the paper's G1 example values; the
rewards are the fixed example sequence of `run_ras_demo.py`.

## How to reproduce

```bash
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/LimJiyu99__crisp-robot-behavior.git
cd LimJiyu99__crisp-robot-behavior
docker build -t osrr/limjiyu99__crisp-robot-behavior:demo .
docker run --rm --cpus=3 -e NVIDIA_VISIBLE_DEVICES=void --name osrr_crisp osrr/limjiyu99__crisp-robot-behavior:demo
# keep outputs (metadata, ROM images, MP4, keyframes):
mkdir -p out && docker run --rm --cpus=3 -e NVIDIA_VISIBLE_DEVICES=void -u "$(id -u):$(id -g)" \
  -e CRISP_OUTPUT_DIR=/out -v "$PWD/out:/out" --name osrr_crisp osrr/limjiyu99__crisp-robot-behavior:demo
```

## Limitations / notes

- The paper's method (Behavior Generator, Joint Code Generator, VLM Motion Evaluator, refinement loop), its prompts, and the user-study data are not released; the trajectory here is hand-written, and RAS uses the fixed example rewards from `run_ras_demo.py`. None of the paper's quantitative results can be reproduced. The full system would also need a paid VLM API, which was not used.
- The G1 is fixed at the pelvis (freejoint removed) so it does not fall; the paper's simulation setup for G1 balance is not described in the repo.
- CPU-only (OSMesa). No GPU path was needed; MuJoCo EGL rendering on a GPU would make the video step faster (needs `libegl1` and `MUJOCO_GL=egl`), not tested.
- Pillow 11.3 prints a DeprecationWarning for `Image.fromarray(..., mode="RGB")` in `crisp_utils/renderer.py` (removed in Pillow 13); harmless with the pinned version.

## Reviewer note (2026-12-18)

Checked in the source and logs:
- README.md (around line 100) states that the end-to-end LLM/VLM components (behavior generation, joint-code generation, critique and replanning), the prompts and the study data are not included.
- run3.log shows `9 passed` and `[demo] RESULT: PASS`.
- Only untracked files were added to the repo.

The result stays partial, not skipped_nn: the released MuJoCo utilities (range-of-motion rendering, trajectory video, keyframe logger, RAS search) run on the Menagerie G1 without any API. No paper result can be reproduced, because the VLM pipeline and the study data are not released. The trajectories and rewards are fixed examples, and the G1 base is fixed for the demo.
