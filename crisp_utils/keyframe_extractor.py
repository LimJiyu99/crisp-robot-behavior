"""Kinematic keyframe selection from recorded MuJoCo position and velocity."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Sequence

import numpy as np

from .trajectory_runner import StateSample


@dataclass(frozen=True)
class Keyframe:
    """A selected state-sample index, timestamp, and selection reason."""

    sample_index: int
    timestamp: float
    reason: str


@dataclass(frozen=True)
class KeyframeSelection:
    """JSON-serializable keyframe selection metadata."""

    tracked_velocity_index: int | None
    keyframes: list[Keyframe]

    def to_dict(self) -> dict[str, object]:
        """Return selection metadata in JSON-compatible form."""

        return asdict(self)


def target_pose_completion(samples: Sequence[StateSample]) -> KeyframeSelection:
    """Select the final recorded state for a single target-pose movement."""

    if not samples:
        raise ValueError("Cannot select a target-pose keyframe from an empty state history.")
    last = samples[-1]
    return KeyframeSelection(None, [Keyframe(last.index, last.timestamp, "target_pose_completion")])


def zero_crossing_indices(
    samples: Sequence[StateSample], velocity_index: int, velocity_epsilon: float = 1e-3
) -> list[int]:
    """Find turning-point samples where a tracked angular velocity changes sign.

    Exact zero samples are retained as candidates.  For a sign transition, the
    sample with the smallest absolute velocity between the two nonzero samples
    is selected, matching the zero-angular-velocity idea in the paper.
    """

    if velocity_epsilon < 0:
        raise ValueError("velocity_epsilon cannot be negative.")
    if len(samples) < 2:
        return []
    if any(velocity_index >= len(sample.qvel) for sample in samples):
        raise ValueError(f"Velocity index {velocity_index} is outside the recorded qvel vectors.")

    velocities = np.asarray([sample.qvel[velocity_index] for sample in samples], dtype=float)
    signs = np.where(np.abs(velocities) <= velocity_epsilon, 0, np.sign(velocities)).astype(int)
    crossings: list[int] = []
    previous_nonzero: int | None = None
    for current, sign in enumerate(signs):
        if sign == 0:
            continue
        if previous_nonzero is not None and signs[previous_nonzero] != sign:
            window = velocities[previous_nonzero : current + 1]
            crossings.append(previous_nonzero + int(np.argmin(np.abs(window))))
        previous_nonzero = current
    return sorted(set(crossings))


def _deduplicate_indices(
    samples: Sequence[StateSample], indices: list[int], minimum_interval_s: float, similarity_threshold: float
) -> list[int]:
    if minimum_interval_s < 0 or similarity_threshold < 0:
        raise ValueError("minimum_interval_s and similarity_threshold cannot be negative.")
    kept: list[int] = []
    for index in sorted(set(indices)):
        candidate = samples[index]
        if kept:
            previous = samples[kept[-1]]
            if candidate.timestamp - previous.timestamp < minimum_interval_s:
                continue
            if np.max(np.abs(np.asarray(candidate.qpos) - np.asarray(previous.qpos))) <= similarity_threshold:
                continue
        kept.append(index)
    return kept


def continuous_motion_keyframes(
    samples: Sequence[StateSample],
    velocity_index: int,
    *,
    velocity_epsilon: float = 1e-3,
    minimum_interval_s: float = 0.2,
    similarity_threshold: float = 0.01,
    include_endpoints: bool = True,
) -> KeyframeSelection:
    """Select de-duplicated zero-crossing keyframes for continuous motion.

    Endpoints are included by default to preserve the beginning and end of the
    motion context; set ``include_endpoints=False`` for turning points only.
    """

    if not samples:
        raise ValueError("Cannot select continuous-motion keyframes from an empty state history.")
    crossing_indices = zero_crossing_indices(samples, velocity_index, velocity_epsilon)
    candidates = list(crossing_indices)
    if include_endpoints:
        candidates = [0, *candidates, len(samples) - 1]
    selected = _deduplicate_indices(samples, candidates, minimum_interval_s, similarity_threshold)
    crossings = set(crossing_indices)
    keyframes = [
        Keyframe(
            sample_index=samples[index].index,
            timestamp=samples[index].timestamp,
            reason="zero_angular_velocity" if index in crossings else "endpoint",
        )
        for index in selected
    ]
    return KeyframeSelection(velocity_index, keyframes)
