# 🎧 CustomerSupport OpenEnv

> An autonomous customer support environment for ticket triage and resolution.  
> Built for the **OpenEnv Hackathon** (Meta × HuggingFace × Scaler).

---

## Why This Matters

Customer support is one of the most consequential real-world tasks an AI agent can learn. Every interaction involves reading a complex situation, navigating competing policies, and producing a response that balances speed, accuracy, and empathy. Unlike games or toy benchmarks, a support agent that performs well here is directly deployable.

This environment models that exact workflow as a Reinforcement Learning problem — giving agents a support ticket, a policy knowledge base, and a structured interaction loop where every action is graded and rewarded. The result is a benchmark where frontier models can be measurably compared and where the gap between a keyword-stuffing bot and a genuinely reasoning agent is clearly visible in the scores.

---

## 📖 Overview

The environment models three real-world support stages as sequential RL tasks:

| Stage | Task | Difficulty |
|---|---|---|
| `ticket_triage` | Identify category, urgency, sentiment, and reasoning | Easy |
| `info_retrieval` | Retrieve order data and cite relevant policy sections | Medium |
| `ticket_resolution` | Produce a full structured resolution recommendation | Hard |

An AI agent receives a support ticket observation, takes an action, and receives a dense reward signal at every step — not just at the end. The grader uses **regex-based weighted rubrics** (not substring matching) to prevent keyword stuffing and reward genuine reasoning.

---

## 🧱 Project Structure

```
customer-support-openenv/
│
├── src/
│   └── envs/
│       └── customer_support/
│           ├── models.py           # Pydantic: Action, Observation, State
│           ├── client.py           # HTTPEnvClient (agent-facing interface)
│           │
│           └── server/
│               ├── app.py          # FastAPI: /reset /step /state /health
│               ├── environment.py  # Core RL episode logic
│               ├── reward.py       # Dense reward function
│               │
│               ├── data/
│               │   └── support_cases.py   # 12 structured support cases
│               │
│               ├── graders/
│               │   └── support_grader.py  # Weighted regex grader
│               │
│               └── Dockerfile      # Production container
│
├── inference.py                    # Baseline LLM agent
├── test.py                         # Unit + integration tests
├── openenv.yaml                    # Validator metadata
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🚀 Quick Start (Under 5 Minutes)

### 1. Clone and install

```bash
git clone https://github.com/your-org/customer-support-openenv
cd customer-support-openenv
pip install -r requirements.txt
pip install -e .
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env — add your HF_TOKEN and MODEL_NAME
```

### 3. Start the server

```bash
uvicorn src.envs.customer_support.server.app:app --host 0.0.0.0 --port 7860
```

### 4. Run tests

```bash
python test.py          # grader + reward + environment (no server needed)
python test.py --api    # also tests API endpoints (server must be running)
```

### 5. Run the baseline agent

```bash
export HF_TOKEN=your_token_here
python inference.py
```

---

## 🐳 Docker

```bash
# Build
docker build -f src/envs/customer_support/server/Dockerfile -t support-openenv .

# Run
docker run -p 7860:7860 \
  -e HF_TOKEN=your_token_here \
  -e MODEL_NAME=Qwen/Qwen2.5-72B-Instruct \
  support-openenv
```

The container runs as a **non-root user** (`appuser`) and includes a `HEALTHCHECK` for the HuggingFace Space deployment gate.

---

## 🌐 API Reference

### `POST /reset`

Start a new support ticket episode.

**Request:**
```json
{ "difficulty": "easy" }  // optional: "easy" | "medium" | "hard"
```

**Response:**
```json
{
  "observation": {
    "case_id": "TCK-001",
    "title": "Incorrect charge on monthly subscription",
    "facts": "Customer John Rivera reports being charged $49.99...",
    "case_type": "billing",
    "urgency": "medium",
    "customer_segment": "standard",
    "relief_sought": "Full refund of $40 overcharge",
    "conversation_history": [],
    "current_stage": "ticket_triage",
    "step_count": 0,
    "max_steps": 5
  },
  "episode_id": "a3f9c821-...",
  "info": { "message": "Episode started.", "difficulty": "easy" }
}
```

---

### `POST /step`

Submit an agent action.

**Request:**
```json
{
  "action_type": "triage",
  "response": "This is a billing issue. The customer is frustrated..."
}
```

**Response:**
```json
{
  "observation": { "...": "next state" },
  "reward": 0.68,
  "done": false,
  "info": {
    "step_score": 0.70,
    "reward_breakdown": {
      "step_score": 0.70,
      "step_penalty": 0.02,
      "final_bonus": 0.0,
      "total_reward": 0.68
    },
    "stage_completed": "ticket_triage",
    "total_reward": 0.68
  }
}
```

---

### `GET /state`

Get current internal state snapshot (does not advance the episode).

```json
{
  "episode_id": "a3f9c821-...",
  "case_id": "TCK-001",
  "difficulty": "easy",
  "current_stage": "info_retrieval",
  "step_count": 1,
  "max_steps": 5,
  "total_reward": 0.68,
  "done": false,
  "conversation_history": [...],
  "last_reward": 0.68
}
```

---

### `GET /health`

```json
{ "status": "ok", "version": "1.0.0", "environment": "CustomerSupport-OpenEnv" }
```

---

## 🧮 Reward Function

Dense reward — the agent gets a signal at every step, not just the final one:

```
reward = clamp(step_score - (0.02 × steps_taken) + final_bonus, 0.0, 1.0)
```

| Component | Value | Description |
|---|---|---|
| `step_score` | 0.0–1.0 | Grader output for this step |
| `step_penalty` | 0.02 × steps | Encourages efficient resolution |
| `final_bonus` | +0.10 | Only if `done=True` AND `step_score ≥ 0.8` |

---

## 🧪 Grader Design

The grader uses **regex pattern matching with word boundaries** — not substring search. This prevents keyword stuffing (listing "billing technical shipping" to score 1.0 without reasoning).

### Ticket Triage (Easy)
| Criterion | Weight | How Detected |
|---|---|---|
| Correct category | 50% | Regex with stuffing penalty if 3+ other categories also present |
| Sentiment identified | 20% | Boundary-matched sentiment terms |
| Urgency assessed | 20% | Urgency level with boundary matching |
| Reasoning present | 10% | ≥2 sentences with substantive content |

### Info Retrieval (Medium)
| Criterion | Weight | How Detected |
|---|---|---|
| Data retrieved | 40% | Case ID + order ID in response |
| Policy cited | 25% | Policy section keywords + section numbers |
| Facts addressed | 20% | Customer name + dollar amounts |
| Reasoning chain | 15% | Multi-step connectors + sentence count |

### Ticket Resolution (Hard)
| Criterion | Weight | How Detected |
|---|---|---|
| Resolution elements covered | 40% | Regex match on expected element keywords |
| Policy cited | 20% | Named policy + section numbers |
| Relief addressed | 20% | Relief-sought terms in response |
| Structured format | 10% | Markdown headers, bullets, or numbered steps |
| Word count adequate | 10% | ≥150 words for full credit |

---

## 📚 Dataset

12 structured support cases across three difficulty tiers, sampled with `random.seed(42)`.

| ID | Title | Difficulty | Type |
|---|---|---|---|
| TCK-001 | Incorrect charge on monthly subscription | Easy | billing |
| TCK-002 | Password reset email not received | Easy | technical |
| TCK-003 | Order arrived damaged | Easy | shipping |
| TCK-004 | Unable to cancel subscription | Easy | account |
| TCK-005 | Return window dispute for delayed shipment | Medium | returns |
| TCK-006 | Promotional discount not applied | Medium | billing |
| TCK-007 | 2FA lockout after device change | Medium | technical |
| TCK-008 | Subscription plan mismatch after sales upgrade | Medium | billing |
| TCK-009 | Custom-engraved item damaged in transit | Hard | returns |
| TCK-010 | Auto-renewal charge after documented cancellation | Hard | billing |
| TCK-011 | Account takeover — unauthorized purchases | Hard | account |
| TCK-012 | SLA breach on enterprise support contract | Hard | technical |

Hard cases deliberately include **conflicting policies**, **missed reporting windows**, and **ambiguous prior history** to prevent frontier models from solving them with pattern matching alone.

---

## 🔒 Security

- Request bodies capped at **10KB**
- All string inputs sanitized to **5000 characters max**
- No tracebacks exposed in API error responses
- All credentials loaded via `os.getenv()` — never hardcoded
- Docker container runs as **non-root** (`appuser`)

---

## 📦 Baseline Results

*Run `python inference.py` after starting the server to reproduce:*

| Difficulty | Case | Total Reward | Steps |
|---|---|---|---|
| Easy | TCK-001 | ~0.85 | 3 |
| Medium | TCK-005 | ~0.65 | 3 |
| Hard | TCK-009 | ~0.45 | 3 |

Results are reproducible with `random.seed(42)`.

---

## ✅ OpenEnv Validation

```bash
openenv validate
```

Checks:
- `openenv.yaml` structure and API spec compliance
- All 3 required endpoints respond correctly
- Graders return values in `[0.0, 1.0]`
- Docker build succeeds

---

## 🔗 Links

- [HuggingFace Space](https://huggingface.co/spaces/) — *Deploy after April 6*
- [Hackathon Portal](https://openenv.scaler.com)
- [OpenEnv Core Spec](https://github.com/openenv/openenv-core)
