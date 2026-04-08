"""
environment.py — Core RL logic for CustomerSupport OpenEnv.

Manages episode state, task sampling, observation construction, and
step transitions. Completely decoupled from the API layer.
"""

from __future__ import annotations

import random
import uuid
from typing import Any, Dict, Optional, Tuple

from src.envs.customer_support.models import (
    Action,
    ActionType,
    Difficulty,
    Observation,
    State,
    TaskStage,
)
from .data.support_cases import EASY_CASES, MEDIUM_CASES, HARD_CASES
from .graders.support_grader import grade
from .reward import compute_reward, reward_breakdown

# Reproducible baseline runs
random.seed(42)

# Map task stages to the action types expected at each stage
STAGE_TO_ACTION: Dict[TaskStage, ActionType] = {
    TaskStage.TICKET_TRIAGE:     ActionType.TRIAGE,
    TaskStage.INFO_RETRIEVAL:    ActionType.RETRIEVE,
    TaskStage.TICKET_RESOLUTION: ActionType.RESOLVE,
}

# Workflow: ordered sequence of stages per episode
WORKFLOW: list[TaskStage] = [
    TaskStage.TICKET_TRIAGE,
    TaskStage.INFO_RETRIEVAL,
    TaskStage.TICKET_RESOLUTION,
]

# Max steps per episode (safety limit)
MAX_STEPS = 5


class CustomerSupportEnvironment:
    """
    Single-episode CustomerSupport RL environment.

    One instance manages one episode at a time. Call reset() to start a
    fresh episode, then step() repeatedly until done=True.
    """

    def __init__(self) -> None:
        self._state: Optional[State] = None
        self._case: Optional[Dict[str, Any]] = None
        self._rng = random.Random(42)   # isolated RNG per instance

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def reset(self, difficulty: Optional[str] = None) -> Tuple[Observation, str]:
        """
        Start a new episode.

        Args:
            difficulty: 'easy' | 'medium' | 'hard' | None (random)

        Returns:
            (Observation, episode_id)
        """
        self._case, diff_enum = self._sample_case(difficulty)
        episode_id = str(uuid.uuid4())

        self._state = State(
            episode_id=episode_id,
            case_id=self._case["case_id"],
            difficulty=diff_enum,
            current_stage=WORKFLOW[0],
            step_count=0,
            max_steps=MAX_STEPS,
            total_reward=0.0,
            done=False,
            conversation_history=[],
            last_action=None,
            last_reward=0.0,
            metadata={"workflow_index": 0},
        )

        obs = self._build_observation()
        return obs, episode_id

    def step(self, action: Action) -> Tuple[Observation, float, bool, Dict[str, Any]]:
        """
        Advance the episode by one step.

        Args:
            action: Action submitted by the agent.

        Returns:
            (Observation, reward, done, info)

        Raises:
            RuntimeError: If called before reset() or after episode is done.
        """
        if self._state is None or self._case is None:
            raise RuntimeError("Environment not initialized. Call reset() first.")
        if self._state.done:
            raise RuntimeError("Episode is already done. Call reset() to start a new episode.")

        # Increment step counter
        self._state.step_count += 1

        # Record the agent's turn in conversation history
        self._state.conversation_history.append({
            "role": "agent",
            "content": action.response,
            "action_type": action.action_type.value,
            "stage": self._state.current_stage.value,
        })

        # Grade the response for the current stage
        step_score = grade(
            response=action.response,
            case=self._case,
            task_type=self._state.current_stage.value,
        )

        # Determine if this is the final step
        workflow_idx: int = self._state.metadata.get("workflow_index", 0)
        is_last_stage = workflow_idx >= len(WORKFLOW) - 1
        max_steps_reached = self._state.step_count >= self._state.max_steps

        done = is_last_stage or max_steps_reached

        # Compute reward
        reward = compute_reward(
            step_score=step_score,
            steps_taken=self._state.step_count,
            done=done,
        )
        breakdown = reward_breakdown(step_score, self._state.step_count, done)

        # Update state
        self._state.total_reward = min(
            round(self._state.total_reward + reward, 4), 1.0
        )
        self._state.last_action = action
        self._state.last_reward = reward
        self._state.done = done

        # Advance workflow stage (unless episode is done)
        if not done:
            next_idx = workflow_idx + 1
            self._state.metadata["workflow_index"] = next_idx
            self._state.current_stage = WORKFLOW[next_idx]

        obs = self._build_observation()

        info = {
            "step_score": step_score,
            "reward_breakdown": breakdown,
            "stage_completed": WORKFLOW[workflow_idx].value,
            "total_reward": self._state.total_reward,
        }

        return obs, reward, done, info

    def get_state(self) -> State:
        """Return a copy of the current state (does not advance the episode)."""
        if self._state is None:
            raise RuntimeError("Environment not initialized. Call reset() first.")
        return self._state.model_copy(deep=True)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _sample_case(self, difficulty: Optional[str]) -> Tuple[Dict[str, Any], Difficulty]:
        """Sample a support case from the appropriate difficulty pool."""
        pool_map = {
            "easy":   (EASY_CASES,   Difficulty.EASY),
            "medium": (MEDIUM_CASES, Difficulty.MEDIUM),
            "hard":   (HARD_CASES,   Difficulty.HARD),
        }

        if difficulty and difficulty in pool_map:
            pool, diff_enum = pool_map[difficulty]
        else:
            # Default: uniform random across all difficulties
            all_cases = EASY_CASES + MEDIUM_CASES + HARD_CASES
            case = self._rng.choice(all_cases)
            diff_str = case["difficulty"]
            return case, Difficulty(diff_str)

        case = self._rng.choice(pool)
        return case, diff_enum

    def _build_observation(self) -> Observation:
        """Construct an Observation from the current state and case."""
        assert self._state is not None
        assert self._case is not None

        return Observation(
            case_id=self._case["case_id"],
            title=self._case["title"],
            facts=self._case["facts"],
            case_type=self._case["case_type"],
            urgency=self._case["urgency"],
            customer_segment=self._case["customer_segment"],
            relief_sought=self._case["relief_sought"],
            conversation_history=list(self._state.conversation_history),
            current_stage=self._state.current_stage,
            step_count=self._state.step_count,
            max_steps=self._state.max_steps,
        )
