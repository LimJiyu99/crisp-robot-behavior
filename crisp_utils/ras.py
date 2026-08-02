"""Standalone Reward-based Adaptive Search (RAS), without VLM or simulation code."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Sequence

import numpy as np


@dataclass(frozen=True)
class RASConfig:
    """Parameters for the search-width rule reported in the CRISP paper."""

    candidate_count: int = 3
    reward_threshold: float = 8.0
    sigma_base: float = 0.6
    alpha: float = 0.4
    beta: float = 1.5
    seed: int | None = None

    def __post_init__(self) -> None:
        if self.candidate_count <= 0:
            raise ValueError("candidate_count must be positive.")
        if self.reward_threshold <= 5:
            raise ValueError("reward_threshold must be greater than 5 for the stated RAS regions.")
        if self.sigma_base <= 0:
            raise ValueError("sigma_base must be positive.")
        if not 0 < self.alpha < 1:
            raise ValueError("alpha must satisfy 0 < alpha < 1 for fine-grained search.")
        if self.beta <= 1:
            raise ValueError("beta must be greater than 1 for broad search.")


@dataclass(frozen=True)
class RASIteration:
    """One evaluated candidate set and any generated successor candidates."""

    iteration: int
    input_best_joint_value: float
    previous_candidates: list[float]
    rewards: list[float]
    current_best_candidate: float
    current_best_reward: float
    search_width: float | None
    next_candidates: list[float]
    terminated: bool


@dataclass(frozen=True)
class RASResult:
    """Result returned by one standalone RAS update."""

    current_best_candidate: float
    current_best_reward: float
    best_overall_candidate: float
    best_overall_reward: float
    search_width: float | None
    next_candidates: list[float]
    terminated: bool
    history: list[RASIteration]

    def to_dict(self) -> dict[str, object]:
        """Return all fields in JSON-serializable form."""

        return asdict(self)


class RewardBasedAdaptiveSearch:
    """Implement the paper's normal-sampling and width-update portion of RAS.

    The caller supplies candidates and scalar rewards from an external source.
    This class neither renders images nor evaluates rewards, selects another
    joint, calls a model, or runs a replanning loop.
    """

    def __init__(self, config: RASConfig = RASConfig()) -> None:
        """Create a reproducible search instance."""

        self.config = config
        self._rng = np.random.default_rng(config.seed)
        self._history: list[RASIteration] = []
        self._best_overall_candidate: float | None = None
        self._best_overall_reward = float("-inf")

    def update(
        self,
        *,
        current_best_joint_value: float,
        joint_minimum: float,
        joint_maximum: float,
        previous_candidate_values: Sequence[float],
        rewards: Sequence[float],
    ) -> RASResult:
        """Score one candidate set and generate its next three candidates.

        ``previous_candidate_values`` and ``rewards`` must have the configured
        candidate count (three by default). The maximum-reward value is the
        center of the next normal distribution. If that reward meets the
        threshold, no successor candidates are generated. Inputs and full
        history remain numeric and JSON-serializable.
        """

        if joint_minimum > joint_maximum:
            raise ValueError("joint_minimum cannot exceed joint_maximum.")
        if not joint_minimum <= current_best_joint_value <= joint_maximum:
            raise ValueError("current_best_joint_value must lie within joint limits.")
        if len(previous_candidate_values) != self.config.candidate_count:
            raise ValueError(f"Expected {self.config.candidate_count} previous candidate values.")
        if len(rewards) != self.config.candidate_count:
            raise ValueError(f"Expected {self.config.candidate_count} rewards.")

        candidates = np.asarray(previous_candidate_values, dtype=float)
        reward_values = np.asarray(rewards, dtype=float)
        if not np.all(np.isfinite(candidates)) or not np.all(np.isfinite(reward_values)):
            raise ValueError("RAS candidates and rewards must be finite numbers.")
        if np.any(candidates < joint_minimum) or np.any(candidates > joint_maximum):
            raise ValueError("previous_candidate_values must already be clipped to joint limits.")

        winner_index = int(np.argmax(reward_values))
        current_best_candidate = float(candidates[winner_index])
        current_best_reward = float(reward_values[winner_index])
        if current_best_reward >= self._best_overall_reward:
            self._best_overall_reward = current_best_reward
            self._best_overall_candidate = current_best_candidate

        terminated = current_best_reward >= self.config.reward_threshold
        search_width: float | None
        next_candidates: list[float]
        if terminated:
            search_width = None
            next_candidates = []
        else:
            search_width = (
                self.config.alpha * self.config.sigma_base
                if current_best_reward >= 5
                else self.config.beta * self.config.sigma_base
            )
            sampled = self._rng.normal(current_best_candidate, search_width, self.config.candidate_count)
            next_candidates = [float(value) for value in np.clip(sampled, joint_minimum, joint_maximum)]

        iteration = RASIteration(
            iteration=len(self._history),
            input_best_joint_value=float(current_best_joint_value),
            previous_candidates=[float(value) for value in candidates],
            rewards=[float(value) for value in reward_values],
            current_best_candidate=current_best_candidate,
            current_best_reward=current_best_reward,
            search_width=search_width,
            next_candidates=next_candidates,
            terminated=terminated,
        )
        self._history.append(iteration)
        assert self._best_overall_candidate is not None
        return RASResult(
            current_best_candidate=current_best_candidate,
            current_best_reward=current_best_reward,
            best_overall_candidate=self._best_overall_candidate,
            best_overall_reward=self._best_overall_reward,
            search_width=search_width,
            next_candidates=next_candidates,
            terminated=terminated,
            history=list(self._history),
        )
