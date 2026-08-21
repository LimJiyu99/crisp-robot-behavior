# Implementation notes

## ROM states and camera views

The paper describes default plus two samples at 50% of the distance from the
default to each limit. `safe_range_values()` applies that rule to finite joint
or control ranges. Direct one-DOF joint targets write the relevant qpos and
call forward kinematics; direct actuators receive a bounded ctrl value and are
simulated for configurable settling steps.

For every state, `joint_visualizer.py` saves separate full-body and zoomed
images. The full view is centered and scaled from the current scene geometry;
the zoom looks at the body attached to the directly transmitted joint. Tendon
and site actuators have no unique direct-joint body and therefore use the
full-body fallback unless the caller selects a joint itself.

## Trajectory and video handling

Trajectories are numeric target poses, piecewise-linear points, sinusoidal
values, or declared YAML/JSON/CSV data. They are never converted to Python or
evaluated dynamically. Actuator names are validated and finite control ranges
are clipped on each step. State logs contain qpos, qvel, ctrl, sample index,
and timestamp. `VideoRecorder` samples rendered RGB frames at a requested FPS
and delegates encoding to `imageio-ffmpeg`; the example video excludes a
duplicate terminal frame so encoded duration tracks the simulated interval.

## Keyframes

For target poses, the final state is selected. For continuous motion, the
tracked joint's qvel is used to detect sign changes. The candidate with the
smallest absolute velocity across a sign transition is selected, then minimum
time spacing and qpos-similarity filtering remove redundant frames. This
handling and filtering define a consistent duplicate policy.
`dual_view_logger.py` restores the selected simulation state and writes a
full/zoom pair plus JSON metadata.

## Standalone RAS

`ras.py` implements only the paper's numeric update after external candidate
rewards are available. It defaults to the paper's three candidates (the caller
may set the explicit candidate-count input), selects the maximum-reward
candidate, stops at reward >= 8, samples from a normal distribution centered at
that candidate, clips to the supplied limits, and uses:

```text
sigma = alpha * sigma_base,  5 <= best_reward < threshold
sigma = beta  * sigma_base,  best_reward < 5
```

The defaults are threshold 8, `sigma_base=0.6`, `alpha=0.4`, and `beta=1.5`,
the example values reported for G1 in the paper. A seed makes samples
reproducible and the full iteration history is JSON serializable. Initial
candidate direction, reward production, image processing, failure handoff,
joint reselection, and any overall refinement loop are outside this module.
