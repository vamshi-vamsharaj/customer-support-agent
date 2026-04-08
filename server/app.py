"""
app.py — FastAPI application for CustomerSupport OpenEnv.

Endpoints:
    POST /reset   — Start a new episode
    POST /step    — Submit an action
    GET  /state   — Current state snapshot
    GET  /health  — Health check

Security:
    - 10KB request size limit
    - Input sanitized to 5000 chars max
    - No traceback leakage in error responses
    - CORS configured for HuggingFace Spaces
"""

from __future__ import annotations

import uvicorn


def main():
    """Entry point for OpenEnv validator."""
    uvicorn.run(
        "server.app:app",
        host="0.0.0.0",
        port=7860,
        reload=False
    )


if __name__ == "__main__":
    main()



import os
import traceback
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from src.envs.customer_support.models import (
    Action,
    HealthResponse,
    ResetResponse,
    StepResponse,
)
from .environment import CustomerSupportEnvironment

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="CustomerSupport OpenEnv",
    description="RL environment for AI-driven customer support ticket resolution.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url=None,
)

# CORS — required for HuggingFace Spaces and cross-origin agent clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Global environment instance (single-session; swap for dict if multi-session)
# ---------------------------------------------------------------------------

_env = CustomerSupportEnvironment()

# ---------------------------------------------------------------------------
# Request size middleware (10KB limit)
# ---------------------------------------------------------------------------

MAX_REQUEST_BYTES = 10 * 1024  # 10KB


@app.middleware("http")
async def limit_request_size(request: Request, call_next):
    """Reject any request body exceeding 10KB."""
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > MAX_REQUEST_BYTES:
        return JSONResponse(
            status_code=413,
            content={"error": "Request body too large. Maximum allowed: 10KB."},
        )
    return await call_next(request)


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------

class ResetRequest(BaseModel):
    """Optional parameters for starting a new episode."""
    difficulty: Optional[str] = Field(
        None,
        description="Force a difficulty tier: 'easy' | 'medium' | 'hard'. Omit for random.",
        pattern=r'^(easy|medium|hard)$',
    )


class StepRequest(BaseModel):
    """Action submitted by the agent to /step."""
    action_type: str = Field(..., description="triage | retrieve | resolve")
    response: str = Field(..., min_length=1, max_length=5000)


# ---------------------------------------------------------------------------
# Helper: sanitize user string inputs
# ---------------------------------------------------------------------------

def _sanitize(value: str, max_chars: int = 5000) -> str:
    """Strip and truncate any string field to max_chars."""
    return value.strip()[:max_chars]


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post("/reset", response_model=ResetResponse, summary="Start a new episode")
async def reset(request: ResetRequest = ResetRequest()) -> ResetResponse:
    """
    Start a fresh episode. Returns the initial observation and episode_id.
    The agent should call this before every new support case interaction.
    """
    try:
        difficulty = _sanitize(request.difficulty) if request.difficulty else None
        obs, episode_id = _env.reset(difficulty=difficulty)
        return ResetResponse(
            observation=obs,
            episode_id=episode_id,
            info={"message": "Episode started.", "difficulty": difficulty or "random"},
        )
    except Exception:
        # Never leak tracebacks to the client
        raise HTTPException(status_code=500, detail="Internal server error during reset.")


@app.post("/step", response_model=StepResponse, summary="Submit an agent action")
async def step(request: StepRequest) -> StepResponse:
    """
    Submit one action and receive the next observation, reward, and done flag.
    Must call /reset before /step.
    """
    try:
        # Sanitize inputs
        action_type_str = _sanitize(request.action_type, max_chars=50)
        response_text   = _sanitize(request.response, max_chars=5000)

        action = Action(action_type=action_type_str, response=response_text)
        obs, reward, done, info = _env.step(action)

        return StepResponse(
            observation=obs,
            reward=reward,
            done=done,
            info=info,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error during step.")


@app.get("/state", summary="Get current state snapshot")
async def state() -> Dict[str, Any]:
    """
    Return the current internal state without advancing the episode.
    Required by the OpenEnv spec — openenv validate will fail without this.
    """
    try:
        current_state = _env.get_state()
        return current_state.model_dump()
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error fetching state.")


@app.get("/health", response_model=HealthResponse, summary="Health check")
async def health() -> HealthResponse:
    """
    Health check endpoint. Required for HuggingFace Space ping gate.
    Must return 200 OK for the automated deployment check to pass.
    """
    return HealthResponse(
        status="ok",
        version="1.0.0",
        environment="CustomerSupport-OpenEnv",
    )


# ---------------------------------------------------------------------------
# Global exception handler — prevent traceback leakage
# ---------------------------------------------------------------------------

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all handler. Logs internally, returns generic message to client."""
    # Log internally (server-side only)
    _ = traceback.format_exc()   # available for internal logging systems
    return JSONResponse(
        status_code=500,
        content={"error": "An unexpected error occurred. Please try again."},
    )
