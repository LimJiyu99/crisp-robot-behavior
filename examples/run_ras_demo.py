"""Run RAS with a fixed external reward sequence; no model or simulator is used."""

from __future__ import annotations

import json

from crisp_utils.ras import RASConfig, RewardBasedAdaptiveSearch


def main() -> None:
    """Demonstrate broad, fine-grained, and terminating RAS updates."""

    search = RewardBasedAdaptiveSearch(RASConfig(seed=7))
    candidates = [-0.8, 0.1, 0.6]
    reward_sets = ([3.0, 4.0, 3.5], [5.0, 6.2, 5.8], [8.2, 7.5, 7.8])
    best = 0.1
    result = None
    for rewards in reward_sets:
        result = search.update(
            current_best_joint_value=best,
            joint_minimum=-1.0,
            joint_maximum=1.0,
            previous_candidate_values=candidates,
            rewards=rewards,
        )
        print(json.dumps(result.to_dict(), indent=2))
        if result.terminated:
            break
        best = result.current_best_candidate
        candidates = result.next_candidates
    assert result is not None


if __name__ == "__main__":
    main()
