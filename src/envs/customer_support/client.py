"""
client.py — HTTPEnvClient for CustomerSupport OpenEnv.

Provides a Python interface that mirrors the RL environment API.
Agents (including inference.py) should always use this client rather
than raw HTTP calls to guarantee compatibility.
"""

from __future__ import annotations

import os
from typing import Any, Dict, Optional, Tuple

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .models import Action, Observation, State, StepResponse, ResetResponse


class HTTPEnvClient:
    """
    Client for the CustomerSupport OpenEnv HTTP server.

    Mirrors the environment interface: reset(), step(), state(), health().
    All responses are validated through Pydantic models.

    Usage:
        client = HTTPEnvClient()
        obs, episode_id = client.reset()
        obs, reward, done, info = client.step(
            action_type="triage",
            response="This is a billing issue with medium urgency..."
        )
        state = client.state()
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: int = 30,
        retries: int = 3,
    ) -> None:
        """
        Initialize the HTTP client.

        Args:
            base_url: Server URL. Defaults to ENV_BASE_URL env var or localhost:7860.
            timeout:  Request timeout in seconds.
            retries:  Number of retry attempts on transient failures.
        """
        self.base_url = (
            base_url
            or os.getenv("ENV_BASE_URL", "http://localhost:7860")
        ).rstrip("/")
        self.timeout = timeout

        # Configure retry strategy with exponential backoff
        retry_strategy = Retry(
            total=retries,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self._session = requests.Session()
        self._session.mount("http://", adapter)
        self._session.mount("https://", adapter)
        self._session.headers.update({"Content-Type": "application/json"})

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def reset(self, difficulty: Optional[str] = None) -> Tuple[Observation, str]:
        """
        Start a new episode.

        Args:
            difficulty: 'easy' | 'medium' | 'hard' | None

        Returns:
            (Observation, episode_id)
        """
        payload: Dict[str, Any] = {}
        if difficulty:
            payload["difficulty"] = difficulty

        resp = self._post("/reset", payload)
        parsed = ResetResponse(**resp)
        return parsed.observation, parsed.episode_id

    def step(
        self,
        action_type: str,
        response: str,
    ) -> Tuple[Observation, float, bool, Dict[str, Any]]:
        """
        Submit an action to the environment.

        Args:
            action_type: 'triage' | 'retrieve' | 'resolve'
            response:    Agent's textual response (max 5000 chars).

        Returns:
            (Observation, reward, done, info)
        """
        payload = {
            "action_type": action_type,
            "response": response[:5000],
        }
        resp = self._post("/step", payload)
        parsed = StepResponse(**resp)
        return parsed.observation, parsed.reward, parsed.done, parsed.info

    def state(self) -> Dict[str, Any]:
        """
        Get the current state snapshot (does not advance the episode).

        Returns:
            dict with full State fields.
        """
        return self._get("/state")

    def health(self) -> Dict[str, Any]:
        """Check server health. Returns {"status": "ok", ...}."""
        return self._get("/health")

    # ------------------------------------------------------------------
    # HTTP helpers
    # ------------------------------------------------------------------

    def _post(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            resp = self._session.post(url, json=payload, timeout=self.timeout)
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.HTTPError as exc:
            detail = exc.response.json().get("detail", str(exc)) if exc.response else str(exc)
            raise RuntimeError(f"POST {path} failed [{exc.response.status_code}]: {detail}") from exc
        except requests.exceptions.RequestException as exc:
            raise RuntimeError(f"POST {path} request error: {exc}") from exc

    def _get(self, path: str) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            resp = self._session.get(url, timeout=self.timeout)
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.HTTPError as exc:
            detail = exc.response.json().get("detail", str(exc)) if exc.response else str(exc)
            raise RuntimeError(f"GET {path} failed [{exc.response.status_code}]: {detail}") from exc
        except requests.exceptions.RequestException as exc:
            raise RuntimeError(f"GET {path} request error: {exc}") from exc

    def __repr__(self) -> str:
        return f"HTTPEnvClient(base_url={self.base_url!r})"
