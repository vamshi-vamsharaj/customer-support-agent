"""
reward.py — Dense reward function for CustomerSupport OpenEnv.

Formula:
    reward = clamp(step_score - (0.02 * steps_taken) + final_bonus, 0.0, 1.0)

Where:
    step_score   = grader output in [0.0, 1.0]
    step_penalty = 0.02 × steps_taken  (encourages efficiency)
    final_bonus  = 0.10 if done AND step_score >= 0.8
"""

from __future__ import annotations

import numpy as np


def compute_reward(
    step_score: float,
    steps_taken: int,
    done: bool,
) -> float:
    """
    Compute the dense reward for a single step.

    Args:
        step_score:   Grade returned by the grader (float in [0.0, 1.0]).
        steps_taken:  Number of steps taken so far this episode (int >= 1).
        done:         Whether the episode is terminating after this step.

    Returns:
        float: Reward clamped to [0.0, 1.0].
    """
    # Validate inputs
    step_score = float(np.clip(step_score, 0.0, 1.0))
    steps_taken = max(1, int(steps_taken))

    # Step penalty: encourage the agent to resolve issues efficiently
    step_penalty = 0.02 * steps_taken

    # Final bonus: reward strong, decisive resolutions
    final_bonus = 0.10 if (done and step_score >= 0.8) else 0.0

    raw_reward = step_score - step_penalty + final_bonus

    # Clamp to valid range
    reward = float(np.clip(raw_reward, 0.0, 1.0))

    return round(reward, 4)


def reward_breakdown(
    step_score: float,
    steps_taken: int,
    done: bool,
) -> dict:
    """
    Return a full reward breakdown for logging and debugging.

    Returns:
        dict with keys: step_score, step_penalty, final_bonus, total_reward
    """
    step_score   = float(np.clip(step_score, 0.0, 1.0))
    steps_taken  = max(1, int(steps_taken))
    step_penalty = round(0.02 * steps_taken, 4)
    final_bonus  = 0.10 if (done and step_score >= 0.8) else 0.0
    total        = float(np.clip(step_score - step_penalty + final_bonus, 0.0, 1.0))

    return {
        "step_score":   round(step_score, 4),
        "step_penalty": step_penalty,
        "final_bonus":  final_bonus,
        "total_reward": round(total, 4),
    }
