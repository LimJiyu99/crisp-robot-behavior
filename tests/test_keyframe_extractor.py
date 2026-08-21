"""Pure unit tests for target-pose and angular-velocity keyframe rules."""

from __future__ import annotations

from crisp_utils.keyframe_extractor import continuous_motion_keyframes, target_pose_completion, zero_crossing_indices
from crisp_utils.trajectory_runner import StateSample


def _sample(index: int, velocity: float, position: float) -> StateSample:
    return StateSample(index=index, timestamp=index * 0.1, qpos=[position], qvel=[velocity], ctrl=[0.0])


def test_zero_crossing_prefers_smallest_velocity() -> None:
    """A negative-to-positive velocity transition selects its zero sample."""

    samples = [_sample(0, -1.0, 0.0), _sample(1, -0.1, 0.2), _sample(2, 0.0, 0.3), _sample(3, 0.2, 0.4)]
    assert zero_crossing_indices(samples, 0, velocity_epsilon=0.001) == [2]


def test_continuous_keyframes_apply_minimum_interval_and_target_completion() -> None:
    """Default selection keeps turning points; endpoints remain opt-in."""

    samples = [_sample(0, -1.0, 0.0), _sample(1, 0.0, 0.5), _sample(2, 1.0, 1.0), _sample(3, 1.0, 1.2)]
    selection = continuous_motion_keyframes(samples, 0, minimum_interval_s=0.05, similarity_threshold=0.001)
    assert [frame.sample_index for frame in selection.keyframes] == [1]
    selection = continuous_motion_keyframes(
        samples, 0, minimum_interval_s=0.05, similarity_threshold=0.001, include_endpoints=True
    )
    assert [frame.sample_index for frame in selection.keyframes] == [0, 1, 3]
    completion = target_pose_completion(samples)
    assert completion.keyframes[0].sample_index == 3
    assert completion.keyframes[0].reason == "target_pose_completion"
