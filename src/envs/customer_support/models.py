"""
models.py — Typed contracts for the CustomerSupport OpenEnv.

These Pydantic models define the strict interfaces between the agent,
the environment, and the API layer. Any mismatch is caught at runtime
before it can corrupt a training run.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class ActionType(str, Enum):
    TRIAGE = "triage"
    RETRIEVE = "retrieve"
    RESOLVE = "resolve"


class Difficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class TaskStage(str, Enum):
    TICKET_TRIAGE = "ticket_triage"
    INFO_RETRIEVAL = "info_retrieval"
    TICKET_RESOLUTION = "ticket_resolution"


# ---------------------------------------------------------------------------
# Action — sent by the agent to /step
# ---------------------------------------------------------------------------

class Action(BaseModel):
    """Action submitted by the agent at each step."""

    action_type: ActionType = Field(
        ...,
        description="One of: triage | retrieve | resolve",
    )
    response: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Agent's textual response for this action.",
    )

    @field_validator("response")
    @classmethod
    def sanitize_response(cls, v: str) -> str:
        """Strip leading/trailing whitespace; enforce hard char limit."""
        return v.strip()[:5000]


# ---------------------------------------------------------------------------
# Observation — returned to the agent after reset() and step()
# ---------------------------------------------------------------------------

class Observation(BaseModel):
    """What the agent sees at each timestep."""

    case_id: str = Field(..., description="Unique ticket identifier.")
    title: str = Field(..., description="Short ticket title.")
    facts: str = Field(..., description="Detailed support case description.")
    case_type: str = Field(..., description="billing|technical|shipping|returns|account")
    urgency: str = Field(..., description="low|medium|high|critical")
    customer_segment: str = Field(..., description="Customer tier / segment.")
    relief_sought: str = Field(..., description="What the customer is requesting.")
    conversation_history: List[Dict[str, str]] = Field(
        default_factory=list,
        description="Prior turns in this episode: [{role, content}, ...]",
    )
    current_stage: TaskStage = Field(..., description="Current task stage in the workflow.")
    step_count: int = Field(0, ge=0, description="Steps taken so far this episode.")
    max_steps: int = Field(5, description="Maximum steps before episode terminates.")


# ---------------------------------------------------------------------------
# State — returned by GET /state (internal snapshot)
# ---------------------------------------------------------------------------

class State(BaseModel):
    """Full internal state snapshot (does NOT advance the episode)."""

    episode_id: str = Field(..., description="Unique episode identifier.")
    case_id: str
    difficulty: Difficulty
    current_stage: TaskStage
    step_count: int = Field(0, ge=0)
    max_steps: int = Field(5)
    total_reward: float = Field(0.0, ge=0.0, le=1.0)
    done: bool = False
    conversation_history: List[Dict[str, str]] = Field(default_factory=list)
    last_action: Optional[Action] = None
    last_reward: float = Field(0.0)
    metadata: Dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# StepResponse — full response body from POST /step
# ---------------------------------------------------------------------------

class StepResponse(BaseModel):
    """Response returned by the /step endpoint."""

    observation: Observation
    reward: float = Field(..., ge=0.0, le=1.0)
    done: bool
    info: Dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# ResetResponse — full response body from POST /reset
# ---------------------------------------------------------------------------

class ResetResponse(BaseModel):
    """Response returned by the /reset endpoint."""

    observation: Observation
    episode_id: str
    info: Dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# HealthResponse
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "1.0.0"
    environment: str = "CustomerSupport-OpenEnv"
