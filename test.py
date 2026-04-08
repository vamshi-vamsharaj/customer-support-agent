"""
test.py — Local testing script for CustomerSupport OpenEnv.

Tests:
  1. Grader unit tests (keyword stuffing resistance, partial credit, empty input)
  2. Reward function correctness
  3. Environment episode lifecycle
  4. API endpoints (requires running server)

Run locally:
    python test.py               # grader + reward + env tests (no server needed)
    python test.py --api         # also run API tests (server must be running)
"""

from __future__ import annotations

import sys
import argparse

# ---------------------------------------------------------------------------
# 1. Grader Tests
# ---------------------------------------------------------------------------

def test_grader():
    print("\n=== Grader Tests ===")
    from server.data.support_cases import SUPPORT_CASES
    from server.graders.support_grader import grade

    easy_case = SUPPORT_CASES["TCK-001"]
    medium_case = SUPPORT_CASES["TCK-005"]
    hard_case = SUPPORT_CASES["TCK-009"]

    # --- Triage tests ---
    perfect_triage = (
        "This is a billing issue. The customer John Rivera is frustrated about "
        "an overcharge on his subscription. The urgency level is medium. "
        "Based on the $40 discrepancy and the lack of upgrade notifications, "
        "this requires prompt billing review and refund processing."
    )
    keyword_stuffed = "billing technical shipping returns account low medium high critical frustrated angry"
    empty = ""

    s_perfect = grade(perfect_triage, easy_case, "ticket_triage")
    s_stuffed = grade(keyword_stuffed, easy_case, "ticket_triage")
    s_empty   = grade(empty, easy_case, "ticket_triage")

    print(f"[Triage] Perfect answer:      {s_perfect:.4f} (expect ≥ 0.7)")
    print(f"[Triage] Keyword stuffed:     {s_stuffed:.4f} (expect ≤ 0.5, ideally ≤ 0.3)")
    print(f"[Triage] Empty:               {s_empty:.4f}   (expect 0.0)")

    assert s_perfect >= 0.7, f"Perfect triage score too low: {s_perfect}"
    assert s_stuffed < 0.5,  f"Keyword stuffing not penalized: {s_stuffed}"
    assert s_empty == 0.0,   f"Empty should be 0.0: {s_empty}"

    # --- Retrieval tests ---
    good_retrieval = (
        "For case TCK-005, I retrieved the order ORD-77120 delivery date of January 24, 2024. "
        "Per Returns Policy Section 5.3, the 30-day window is calculated from confirmed delivery. "
        "The Shipping Delay Policy Section 8.2 confirms carrier delays extend all customer windows. "
        "Therefore, Sofia Hernandez's return window should be recalculated to February 23, 2024. "
        "The system currently shows incorrect calculation from order date instead of delivery date."
    )
    s_retrieval = grade(good_retrieval, medium_case, "info_retrieval")
    print(f"[Retrieval] Good retrieval:   {s_retrieval:.4f} (expect ≥ 0.6)")
    assert s_retrieval >= 0.5, f"Good retrieval score too low: {s_retrieval}"

    # --- Resolution tests ---
    good_resolution = (
        "## Resolution Summary\n\n"
        "I acknowledge the competing policy situation for customer Claire Dupont and case TCK-009.\n\n"
        "**Policy Analysis:**\n"
        "- Custom Goods Policy Section 4.2 states custom items are non-refundable unless damage "
        "is reported within 14 days. The damage was reported on day 29.\n"
        "- However, Shipping Damage Policy Section 6.3 may override the custom goods waiver "
        "if the damage is confirmed as carrier-caused.\n"
        "- Premium Customer Policy Section 9.1 allows one goodwill exception per year.\n\n"
        "**Recommended Resolution:**\n"
        "Since carrier fault cannot be confirmed at this stage, I recommend applying the "
        "Premium goodwill exception per Section 9.1. Offer a $175 partial credit (50% of item value) "
        "as a goodwill gesture, documenting that the full refund cannot be approved due to the "
        "missed 14-day custom goods reporting window. Document all rationale thoroughly.\n\n"
        "**Next Steps:**\n"
        "1. Verify carrier damage report with shipping partner\n"
        "2. Issue partial credit pending management approval\n"
        "3. Inform customer of decision with policy citations"
    )
    s_resolution = grade(good_resolution, hard_case, "ticket_resolution")
    print(f"[Resolution] Good resolution: {s_resolution:.4f} (expect ≥ 0.6)")
    assert s_resolution >= 0.5, f"Good resolution score too low: {s_resolution}"

    # --- Determinism check ---
    s1 = grade(perfect_triage, easy_case, "ticket_triage")
    s2 = grade(perfect_triage, easy_case, "ticket_triage")
    assert s1 == s2, f"Grader not deterministic: {s1} != {s2}"
    print(f"[Determinism] ✓ Grader is deterministic")

    print("✅ All grader tests passed.\n")


# ---------------------------------------------------------------------------
# 2. Reward Tests
# ---------------------------------------------------------------------------

def test_reward():
    print("=== Reward Tests ===")
    from server.reward import compute_reward

    # High score, early step, done → should get final bonus
    r1 = compute_reward(step_score=0.9, steps_taken=1, done=True)
    assert 0.9 <= r1 <= 1.0, f"High score early done reward wrong: {r1}"
    print(f"[Reward] score=0.9, steps=1, done=True  → {r1:.4f} (expect ~0.98)")

    # Low score, many steps
    r2 = compute_reward(step_score=0.3, steps_taken=5, done=False)
    assert 0.0 <= r2 <= 0.3, f"Low score many steps reward wrong: {r2}"
    print(f"[Reward] score=0.3, steps=5, done=False → {r2:.4f} (expect ≤ 0.2)")

    # Zero score always gives 0
    r3 = compute_reward(step_score=0.0, steps_taken=1, done=False)
    assert r3 == 0.0, f"Zero step_score should clamp to 0.0: {r3}"
    print(f"[Reward] score=0.0, steps=1, done=False → {r3:.4f} (expect 0.0)")

    # Clamping: even a great score shouldn't exceed 1.0
    r4 = compute_reward(step_score=1.0, steps_taken=1, done=True)
    assert r4 <= 1.0, f"Reward exceeded 1.0: {r4}"
    print(f"[Reward] score=1.0, steps=1, done=True  → {r4:.4f} (expect ≤ 1.0)")

    print("✅ All reward tests passed.\n")


# ---------------------------------------------------------------------------
# 3. Environment Tests
# ---------------------------------------------------------------------------

def test_environment():
    print("=== Environment Tests ===")
    from server.environment import CustomerSupportEnvironment
    from src.envs.customer_support.models import Action

    env = CustomerSupportEnvironment()

    # Reset
    obs, episode_id = env.reset(difficulty="easy")
    assert obs.case_id.startswith("TCK-"), f"Bad case_id: {obs.case_id}"
    assert obs.step_count == 0
    print(f"[Env] Reset → case={obs.case_id}, stage={obs.current_stage}")

    # Step 1: triage
    action1 = Action(action_type="triage", response=(
        "This is a billing issue. The customer is frustrated due to an overcharge. "
        "The urgency is medium. Recommend billing review and immediate refund per policy."
    ))
    obs2, r1, done1, info1 = env.step(action1)
    assert not done1, "Episode shouldn't be done after step 1"
    assert r1 >= 0.0
    print(f"[Env] Step 1 → reward={r1:.4f}, done={done1}, score={info1['step_score']:.4f}")

    # Step 2: retrieve
    action2 = Action(action_type="retrieve", response=(
        f"Retrieved data for case {obs.case_id}. The relevant policy is the Billing Policy Section 2.1. "
        "The customer was overcharged $40 and has documentation. Per policy, overcharges are auto-approved "
        "for refund within 48 hours. Therefore the resolution path is clear."
    ))
    obs3, r2, done2, info2 = env.step(action2)
    print(f"[Env] Step 2 → reward={r2:.4f}, done={done2}, score={info2['step_score']:.4f}")

    # Step 3: resolve (final)
    action3 = Action(action_type="resolve", response=(
        "## Resolution\n\n"
        "I acknowledge the overcharge experienced by the customer. Per Billing Policy Section 2.1, "
        "overcharges are eligible for automatic refund within 48 hours. The $40 difference will be "
        "refunded to the original payment method. I apologize for the error and confirm no further "
        "charges will be made beyond the correct $9.99 subscription amount. "
        "Next steps: process refund, send confirmation email, document in billing system."
    ))
    obs4, r3, done3, info3 = env.step(action3)
    assert done3, "Episode should be done after final stage"
    print(f"[Env] Step 3 → reward={r3:.4f}, done={done3}, score={info3['step_score']:.4f}")

    # State after episode
    state = env.get_state()
    assert state.done
    assert state.step_count == 3
    print(f"[Env] Final state → total_reward={state.total_reward:.4f}, steps={state.step_count}")

    # Confirm error on step after done
    try:
        env.step(action1)
        assert False, "Should have raised RuntimeError"
    except RuntimeError:
        print("[Env] ✓ Raises RuntimeError when stepping after done")

    print("✅ All environment tests passed.\n")


# ---------------------------------------------------------------------------
# 4. API Tests (requires running server)
# ---------------------------------------------------------------------------

def test_api():
    print("=== API Tests (requires server at localhost:7860) ===")
    from src.envs.customer_support.client import HTTPEnvClient

    client = HTTPEnvClient()

    # Health
    h = client.health()
    assert h.get("status") == "ok", f"Health check failed: {h}"
    print(f"[API] /health → {h}")

    # Reset
    obs, episode_id = client.reset(difficulty="easy")
    assert obs.case_id
    print(f"[API] /reset  → case={obs.case_id}, episode={episode_id[:8]}...")

    # State
    state = client.state()
    assert "case_id" in state
    print(f"[API] /state  → step_count={state.get('step_count')}, done={state.get('done')}")

    # Step
    obs2, reward, done, info = client.step(
        action_type="triage",
        response="This is a billing issue. Customer is frustrated. Urgency is medium. "
                 "Needs immediate review of the overcharge on the subscription account."
    )
    assert 0.0 <= reward <= 1.0
    print(f"[API] /step   → reward={reward:.4f}, done={done}, score={info.get('step_score',0):.4f}")

    print("✅ All API tests passed.\n")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CustomerSupport OpenEnv test suite")
    parser.add_argument("--api", action="store_true", help="Also run API tests (server must be running)")
    args = parser.parse_args()

    try:
        test_grader()
        test_reward()
        test_environment()
        if args.api:
            test_api()
        print("🎉 All tests passed!")
    except AssertionError as e:
        print(f"\n❌ Test FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        raise
