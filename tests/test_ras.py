"""Standalone RAS candidate generation, width update, clipping, and termination tests."""

from __future__ import annotations

import pytest

from crisp_utils.ras import RASConfig, RewardBasedAdaptiveSearch


def test_ras_broad_and_fine_widths_are_reproducible() -> None:
    """Rewards below five broaden, while five through threshold fine-tune."""

    search = RewardBasedAdaptiveSearch(RASConfig(sigma_base=0.6, alpha=0.4, beta=1.5, seed=3))
    broad = search.update(
        current_best_joint_value=0.0,
        joint_minimum=-0.2,
        joint_maximum=0.2,
        previous_candidate_values=[-0.1, 0.0, 0.1],
        rewards=[2.0, 4.0, 3.0],
    )
    assert broad.search_width == pytest.approx(0.9)
    assert len(broad.next_candidates) == 3
    assert all(-0.2 <= candidate <= 0.2 for candidate in broad.next_candidates)
    fine = search.update(
        current_best_joint_value=broad.current_best_candidate,
        joint_minimum=-0.2,
        joint_maximum=0.2,
        previous_candidate_values=broad.next_candidates,
        rewards=[5.0, 6.0, 5.5],
    )
    assert fine.search_width == pytest.approx(0.24)
    assert len(fine.history) == 2


def test_ras_terminates_at_threshold() -> None:
    """An eight-or-higher reward returns no next candidate set."""

    search = RewardBasedAdaptiveSearch(RASConfig(seed=1))
    result = search.update(
        current_best_joint_value=0.0,
        joint_minimum=-1.0,
        joint_maximum=1.0,
        previous_candidate_values=[-0.5, 0.25, 0.5],
        rewards=[7.9, 8.0, 6.0],
    )
    assert result.terminated is True
    assert result.current_best_candidate == 0.25
    assert result.next_candidates == []
    assert result.search_width is None
