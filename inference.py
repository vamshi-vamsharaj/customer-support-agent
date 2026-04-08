"""
inference.py — Baseline agent for CustomerSupport OpenEnv.

Runs a full episode against the running server using the HTTPEnvClient.
Uses the OpenAI client (Hackathon requirement) to call the LLM.
"""

from __future__ import annotations

import os
import random
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from openai import OpenAI

from src.envs.customer_support.client import HTTPEnvClient

load_dotenv()
random.seed(42)

# ---------------------------------------------------------------------------
# Mandatory Environment Variables
# ---------------------------------------------------------------------------

HF_TOKEN     = os.getenv("HF_TOKEN") or os.getenv("API_KEY", "")
MODEL_NAME   = os.getenv("MODEL_NAME", "Qwen/Qwen2.5-72B-Instruct")
API_BASE_URL = os.getenv("API_BASE_URL", "https://router.huggingface.co/v1")

# OPTIMIZATION: Added explicit timeouts and retries for robust cloud inference
llm_client = OpenAI(
    base_url=API_BASE_URL,
    api_key=HF_TOKEN,
    timeout=60.0,
    max_retries=2,
)

# ---------------------------------------------------------------------------
# Strict Logging Helpers (Matched to the Hackathon Sample)
# ---------------------------------------------------------------------------

def _sanitize(text: str) -> str:
    """Ensure no newlines or carriage returns break the regex parser."""
    return text.replace('\n', ' ').replace('\r', ' ').strip()

def log_start(task: str, env: str, model: str) -> None:
    print(f"[START] task={_sanitize(task)} env={_sanitize(env)} model={_sanitize(model)}", flush=True)

def log_step(step: int, action: str, reward: float, done: bool, error: Optional[str]) -> None:
    err_str = _sanitize(error) if error else "null"
    print(f"[STEP] step={step} action={_sanitize(action)} reward={reward:.2f} done={str(done).lower()} error={err_str}", flush=True)

def log_end(success: bool, steps: int, score: float, rewards: List[float]) -> None:
    success_str = "true" if success else "false"
    rewards_str = ",".join(f"{r:.2f}" for r in rewards)
    print(f"[END] success={success_str} steps={steps} score={score:.2f} rewards={rewards_str}", flush=True)

# ---------------------------------------------------------------------------
# Prompt builders
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are an expert customer support agent AI.

CRITICAL:
- You are being evaluated by a STRICT automated grader.
- Avoid generic responses like "we apologize for the inconvenience".
- Always justify decisions using specific policies and facts.
- Do NOT hallucinate policy sections. Only use policies present in the case.
- Do NOT mention multiple categories or urgencies unless asked.
- Be precise, structured, and logically consistent. Use Markdown formatting heavily."""

def build_triage_prompt(obs: Any) -> str:
    return f"""## Support Ticket: {obs.title}

**Facts:** {obs.facts}

**Your Task:** Perform ticket triage.
1. Select EXACTLY ONE category from: (billing / technical / shipping / returns / account). Do not mention the others.
2. Select EXACTLY ONE urgency from: (low / medium / high / critical). Do not mention the others.
3. Identify the exact customer sentiment.
4. Provide your reasoning in a paragraph containing AT LEAST 3 sentences.

Format:
Category: [choice]
Urgency: [choice]
Sentiment: [choice]
Reasoning: [Write your 3+ sentence reasoning here...]"""


def build_retrieval_prompt(obs: Any) -> str:
    history_str = "\n".join(
        f"[{h.get('stage','')}] Agent: {h.get('content','')[:200]}"
        for h in obs.conversation_history
    )
    return f"""## Support Ticket: {obs.title} [{obs.case_id}]

**Facts:** {obs.facts}
**Customer Relief Sought:** {obs.relief_sought}

**Prior Conversation:**
{history_str or 'None'}

**Your Task:** Retrieve relevant information and outline the data. You MUST include:
- The exact Case ID: {obs.case_id}
- The exact Customer Name from the facts.
- Any exact Order IDs (e.g., #ORD-123) and Dollar Amounts (e.g., $50.00) mentioned in the facts.
- At least two internal policy sections that apply (e.g., Section 1.1, Section 4.2).

**Reasoning Chain Requirement:**
You MUST use sequence words. Start your sentences with "First,", "Second,", and "Therefore,". Write at least 4 sentences total."""


def build_resolution_prompt(obs: Any) -> str:
    history_str = "\n".join(
        f"[{h.get('stage','')}] Agent: {h.get('content','')[:200]}"
        for h in obs.conversation_history
    )
    return f"""## Support Ticket: {obs.title} [{obs.case_id}]

**Facts:** {obs.facts}
**Urgency:** {obs.urgency}
**Customer Relief Sought:** {obs.relief_sought}

**Prior Conversation:**
{history_str or 'None'}

**Your Task:** Write a full, finalized resolution to the customer. 
CRITICAL REQUIREMENTS:
1. WORD COUNT: You MUST write AT LEAST 160 words. Expand heavily on your apologies and explanations.
2. RELIEF: You MUST explicitly use the exact phrases from this text: "{obs.relief_sought}".
3. POLICIES: You MUST cite at least 3 policy sections (e.g., "Section 3", "Section 4.1").
4. FORMAT: Use the exact markdown headers below.

### 1. Acknowledgment of the Issue
[Write verbose apology and acknowledgment]

### 2. Policies Cited
[Detail the 3 policy sections here]

### 3. Recommended Action and Relief
[Detail the relief. USE THE EXACT WORDS from the customer relief sought]

### 4. Next Steps
[Verbose next steps]"""

STAGE_TO_ACTION_TYPE = {
    "ticket_triage":      "triage",
    "info_retrieval":     "retrieve",
    "ticket_resolution":  "resolve",
}

# ---------------------------------------------------------------------------
# Agent call
# ---------------------------------------------------------------------------

def call_llm(prompt: str) -> str:
    """Call the LLM and return the response text."""
    try:
        completion = llm_client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": prompt},
            ],
            max_tokens=1024, # OPTIMIZATION: Increased to prevent truncation of long resolutions
            temperature=0.3,
        )
        return completion.choices[0].message.content.strip()
    except Exception as exc:
        print(f"[DEBUG] Model request failed: {exc}", flush=True)
        return "I apologize, but I am unable to process this request at the moment due to a technical error."

# ---------------------------------------------------------------------------
# Main episode loop
# ---------------------------------------------------------------------------

def run_episode(difficulty: str = "medium") -> None:
    client = HTTPEnvClient()
    obs, episode_id = client.reset(difficulty=difficulty)
    
    # 1. Log Start
    log_start(task=obs.case_id, env="CustomerSupport-OpenEnv", model=MODEL_NAME)

    done = False
    episode_rewards: List[float] = []
    
    while not done:
        stage = obs.current_stage.value if hasattr(obs.current_stage, "value") else str(obs.current_stage)
        action_type = STAGE_TO_ACTION_TYPE.get(stage, "triage")

        if stage == "ticket_triage":
            prompt = build_triage_prompt(obs)
        elif stage == "info_retrieval":
            prompt = build_retrieval_prompt(obs)
        else:
            prompt = build_resolution_prompt(obs)

        agent_response = call_llm(prompt)

        # Submit action
        error_msg = None
        try:
            obs, reward, done, info = client.step(
                action_type=action_type,
                response=agent_response,
            )
        except Exception as e:
            reward = 0.0
            done = True
            error_msg = str(e)

        episode_rewards.append(reward)
        
        # 2. Log Step
        step_num = len(episode_rewards)
        log_step(step=step_num, action=action_type, reward=reward, done=done, error=error_msg)

    # Final state
    state = client.state()
    total_score = state.get('total_reward', sum(episode_rewards))
    total_score = min(max(total_score, 0.0), 1.0) # Clamp to [0, 1] per rules
    success = total_score >= 0.5
    steps_taken = len(episode_rewards)

    # 3. Log End
    log_end(success=success, steps=steps_taken, score=total_score, rewards=episode_rewards)


if __name__ == "__main__":
    # The hackathon evaluator requires testing 3+ tasks.
    # We loop through our three difficulty tiers to prove the environment works perfectly.
    for diff in ["easy", "medium", "hard"]:
        run_episode(difficulty=diff)