"""
support_cases.py — 12 structured support cases for CustomerSupport OpenEnv.

Cases span three difficulty tiers:
  - Easy   (4 cases): Single-policy, clear-cut scenarios.
  - Medium (4 cases): Multi-policy, requires information retrieval.
  - Hard   (4 cases): Conflicting policies, ambiguous history, edge-cases.

random.seed(42) is set in the environment's task sampler for reproducibility.
"""

from typing import Dict, Any

SUPPORT_CASES: Dict[str, Dict[str, Any]] = {

    # =========================================================================
    # EASY CASES (ticket_triage focused)
    # =========================================================================

    "TCK-001": {
        "case_id": "TCK-001",
        "title": "Incorrect charge on monthly subscription",
        "difficulty": "easy",
        "customer_segment": "standard",
        "year": 2024,
        "facts": (
            "Customer John Rivera reports being charged $49.99 instead of $9.99 "
            "for his Basic Monthly Plan on 2024-03-01. He has been a subscriber "
            "for 8 months and has never missed a payment. His bank statement shows "
            "a single erroneous charge and he has not received any upgrade notifications. "
            "He is requesting an immediate refund of the $40 overcharge."
        ),
        "case_type": "billing",
        "urgency": "medium",
        "relevant_policies": [
            "Billing Policy Section 2.1 — Overcharge Refund (auto-approved within 48h)",
            "Subscription Policy Section 1.3 — No upgrade without explicit consent",
        ],
        "prior_interactions": [],
        "parties": {"customer": "John Rivera", "department": "Billing Support"},
        "relief_sought": "Full refund of $40 overcharge",
        "expected_classification": {
            "category": "billing",
            "urgency": "medium",
            "sentiment": "frustrated",
        },
        "expected_resolution_elements": [
            "acknowledge overcharge",
            "cite Billing Policy Section 2.1",
            "confirm refund timeline 48 hours",
            "apologize for error",
        ],
    },

    "TCK-002": {
        "case_id": "TCK-002",
        "title": "Password reset email not received",
        "difficulty": "easy",
        "customer_segment": "standard",
        "year": 2024,
        "facts": (
            "Customer Priya Patel cannot log in because she never received the "
            "password reset email she requested 30 minutes ago. She has checked "
            "her spam folder and confirmed the email address on file is correct. "
            "Her account is active and in good standing. She needs immediate access "
            "to complete a time-sensitive purchase before a sale ends in 2 hours."
        ),
        "case_type": "technical",
        "urgency": "high",
        "relevant_policies": [
            "Technical Support Policy Section 3.1 — Manual reset available via verified phone",
            "Account Security Policy Section 5.2 — Identity verification required",
        ],
        "prior_interactions": [],
        "parties": {"customer": "Priya Patel", "department": "Technical Support"},
        "relief_sought": "Immediate account access",
        "expected_classification": {
            "category": "technical",
            "urgency": "high",
            "sentiment": "anxious",
        },
        "expected_resolution_elements": [
            "acknowledge urgency",
            "offer manual verification route",
            "cite Technical Support Policy Section 3.1",
            "escalate if sale deadline at risk",
        ],
    },

    "TCK-003": {
        "case_id": "TCK-003",
        "title": "Order arrived damaged",
        "difficulty": "easy",
        "customer_segment": "premium",
        "year": 2024,
        "facts": (
            "Premium customer Linda Zhang received Order #ORD-88421 on 2024-02-28. "
            "The outer packaging was visibly crushed and the ceramic vase inside arrived "
            "in three pieces. She photographed the damage and uploaded images within "
            "24 hours of delivery. The item cost $129.99 and was a birthday gift. "
            "She is requesting a replacement shipped overnight."
        ),
        "case_type": "shipping",
        "urgency": "high",
        "relevant_policies": [
            "Returns & Damage Policy Section 6.1 — Damaged goods replacement within 72h",
            "Premium Customer Policy Section 9.2 — Complimentary overnight shipping on replacements",
        ],
        "prior_interactions": [],
        "parties": {"customer": "Linda Zhang", "department": "Fulfillment & Returns"},
        "relief_sought": "Replacement item with overnight shipping",
        "expected_classification": {
            "category": "shipping",
            "urgency": "high",
            "sentiment": "disappointed",
        },
        "expected_resolution_elements": [
            "acknowledge damage with empathy",
            "cite Returns & Damage Policy Section 6.1",
            "approve overnight replacement per Premium Policy Section 9.2",
            "request photo evidence confirmation",
        ],
    },

    "TCK-004": {
        "case_id": "TCK-004",
        "title": "Unable to cancel subscription",
        "difficulty": "easy",
        "customer_segment": "standard",
        "year": 2024,
        "facts": (
            "Customer Marcus Webb has been trying to cancel his Annual Plan for three days. "
            "The cancellation button in his account settings is greyed out. He submitted "
            "a support form two days ago and received no response. His renewal date is "
            "in 5 days and he does not want to be charged another $99. He is not disputing "
            "past charges, only preventing the upcoming renewal."
        ),
        "case_type": "account",
        "urgency": "high",
        "relevant_policies": [
            "Cancellation Policy Section 7.1 — Cancellation must be processed 48h before renewal",
            "Customer Rights Policy Section 1.1 — Right to cancel without penalty",
        ],
        "prior_interactions": [
            "2024-03-05: Customer submitted web form requesting cancellation. No agent reply logged.",
        ],
        "parties": {"customer": "Marcus Webb", "department": "Account Management"},
        "relief_sought": "Immediate cancellation before renewal date",
        "expected_classification": {
            "category": "account",
            "urgency": "high",
            "sentiment": "frustrated",
        },
        "expected_resolution_elements": [
            "acknowledge failed cancellation flow",
            "manually process cancellation immediately",
            "cite Cancellation Policy Section 7.1",
            "confirm no charge will occur",
        ],
    },

    # =========================================================================
    # MEDIUM CASES (info_retrieval focused)
    # =========================================================================

    "TCK-005": {
        "case_id": "TCK-005",
        "title": "Return window dispute for delayed shipment",
        "difficulty": "medium",
        "customer_segment": "standard",
        "year": 2024,
        "facts": (
            "Customer Sofia Hernandez placed Order #ORD-77120 on 2024-01-10 with standard "
            "7-day shipping. The package was delayed by the carrier and delivered on 2024-01-24 "
            "— 7 days late. She wants to return the item but the system shows her 30-day return "
            "window as expired as of 2024-02-09 (calculated from order date, not delivery date). "
            "She is asking for the window to be recalculated from the delivery date, which "
            "would place her return deadline at 2024-02-23 — still 10 days away."
        ),
        "case_type": "returns",
        "urgency": "medium",
        "relevant_policies": [
            "Returns Policy Section 5.3 — 30-day window from confirmed delivery date",
            "Shipping Delay Policy Section 8.2 — Carrier delays extend all customer windows",
            "Order Policy Section 2.4 — Delivery date is recorded in the fulfillment system",
        ],
        "prior_interactions": [
            "2024-02-08: Customer called, agent incorrectly told her window expired. No escalation.",
        ],
        "parties": {"customer": "Sofia Hernandez", "department": "Returns"},
        "relief_sought": "Return window recalculation from delivery date",
        "expected_classification": {
            "category": "returns",
            "urgency": "medium",
            "sentiment": "confused",
        },
        "expected_resolution_elements": [
            "retrieve delivery date from fulfillment system",
            "cite Returns Policy Section 5.3 — delivery date basis",
            "cite Shipping Delay Policy Section 8.2",
            "approve return window extension",
            "acknowledge prior agent error",
        ],
    },

    "TCK-006": {
        "case_id": "TCK-006",
        "title": "Promotional discount not applied at checkout",
        "difficulty": "medium",
        "customer_segment": "standard",
        "year": 2024,
        "facts": (
            "Customer Derek Okafor used promo code SPRING20 during checkout on 2024-03-15 "
            "for a $200 electronics order. The system accepted the code but the 20% discount "
            "($40) was not reflected in the final charge. His bank statement shows $200 billed. "
            "The promotion was advertised as valid through 2024-03-31 for all electronics. "
            "He has a screenshot of the code acceptance confirmation page."
        ),
        "case_type": "billing",
        "urgency": "medium",
        "relevant_policies": [
            "Promotions Policy Section 3.5 — Accepted codes must be honored; refund if not applied",
            "Billing Policy Section 2.3 — Post-purchase discount credits within 5 business days",
            "Electronics Policy Section 4.1 — All electronics eligible for sitewide promos",
        ],
        "prior_interactions": [],
        "parties": {"customer": "Derek Okafor", "department": "Billing"},
        "relief_sought": "$40 credit or refund",
        "expected_classification": {
            "category": "billing",
            "urgency": "medium",
            "sentiment": "frustrated",
        },
        "expected_resolution_elements": [
            "verify promo code validity from records",
            "cite Promotions Policy Section 3.5",
            "issue $40 credit per Billing Policy Section 2.3",
            "request screenshot as confirmation",
        ],
    },

    "TCK-007": {
        "case_id": "TCK-007",
        "title": "Two-factor authentication locked out after device change",
        "difficulty": "medium",
        "customer_segment": "business",
        "year": 2024,
        "facts": (
            "Business customer Raj Mehta is locked out of his company account after switching "
            "to a new company-issued phone. The 2FA codes are being sent to his old device, "
            "which has already been wiped and decommissioned by IT. He has his employee ID, "
            "company email, last 4 digits of the payment card on file, and a signed letter "
            "from his IT manager. The account manages 15 employee sub-accounts and $3,200/month "
            "in recurring services."
        ),
        "case_type": "technical",
        "urgency": "critical",
        "relevant_policies": [
            "Account Security Policy Section 5.1 — 2FA bypass requires 3-factor identity verification",
            "Business Account Policy Section 11.3 — IT manager authorization accepted as verification factor",
            "Technical Escalation Policy Section 6.2 — Critical business accounts get dedicated senior agent",
        ],
        "prior_interactions": [
            "2024-03-18: Raj called, agent tried standard 2FA reset — failed, no escalation logged.",
        ],
        "parties": {"customer": "Raj Mehta", "department": "Business Technical Support"},
        "relief_sought": "Account access restored with new 2FA device",
        "expected_classification": {
            "category": "technical",
            "urgency": "critical",
            "sentiment": "stressed",
        },
        "expected_resolution_elements": [
            "retrieve account and verify identity factors",
            "cite Account Security Policy Section 5.1",
            "accept IT manager letter per Business Account Policy Section 11.3",
            "escalate to senior agent per Technical Escalation Policy Section 6.2",
        ],
    },

    "TCK-008": {
        "case_id": "TCK-008",
        "title": "Subscription plan mismatch after sales team upgrade",
        "difficulty": "medium",
        "customer_segment": "business",
        "year": 2024,
        "facts": (
            "Business customer Angela Torres signed a contract with the sales team on 2024-02-01 "
            "for the Professional Plan at $299/month with a locked rate for 24 months. "
            "Her account was migrated but shows the Enterprise Plan at $599/month. "
            "She has been billed $599 for February and March. She has the signed contract PDF "
            "and email thread with the sales rep confirming the $299 rate. "
            "She is disputing $600 in total overcharges."
        ),
        "case_type": "billing",
        "urgency": "high",
        "relevant_policies": [
            "Contract Policy Section 12.1 — Signed contracts supersede system defaults",
            "Billing Policy Section 2.5 — Overcharges due to internal errors refunded within 72h",
            "Business Account Policy Section 11.1 — Sales-confirmed rates are binding",
        ],
        "prior_interactions": [
            "2024-03-02: Angela emailed billing@company.com with contract. No response.",
            "2024-03-10: Follow-up email sent. Auto-reply only.",
        ],
        "parties": {"customer": "Angela Torres", "department": "Business Billing"},
        "relief_sought": "Refund of $600 and plan correction to $299/month",
        "expected_classification": {
            "category": "billing",
            "urgency": "high",
            "sentiment": "angry",
        },
        "expected_resolution_elements": [
            "retrieve signed contract from records",
            "cite Contract Policy Section 12.1",
            "approve $600 refund per Billing Policy Section 2.5",
            "correct plan to Professional at $299/month",
            "acknowledge ignored prior emails",
        ],
    },

    # =========================================================================
    # HARD CASES (ticket_resolution focused — conflicting policies, edge cases)
    # =========================================================================

    "TCK-009": {
        "case_id": "TCK-009",
        "title": "Partial refund request for custom-engraved item damaged in transit",
        "difficulty": "hard",
        "customer_segment": "premium",
        "year": 2024,
        "facts": (
            "Premium customer Claire Dupont ordered a custom-engraved silver bracelet (#ORD-99312) "
            "for $349 on 2024-01-15. The item arrived on 2024-01-22 with a hairline crack in the "
            "metal band — not the engraving. She reported it on 2024-02-20, which is 29 days after "
            "delivery. Standard return policy allows 30 days from delivery. However, Custom Goods "
            "Policy Section 4.2 explicitly states custom-engraved items are non-returnable and "
            "non-refundable regardless of condition unless damage is reported within 14 days. "
            "She was previously offered a $50 store credit in a 2024-02-10 interaction she declined. "
            "She is now requesting a full $349 refund or full replacement."
        ),
        "case_type": "returns",
        "urgency": "high",
        "relevant_policies": [
            "Returns Policy Section 5.1 — 30-day return window from delivery",
            "Custom Goods Policy Section 4.2 — Custom items non-refundable unless damage reported within 14 days",
            "Shipping Damage Policy Section 6.3 — Carrier-caused damage may override custom goods waiver",
            "Premium Customer Policy Section 9.1 — Premium customers receive one goodwill exception per year",
        ],
        "prior_interactions": [
            "2024-02-10: Agent offered $50 store credit. Customer declined, requested full refund.",
            "2024-02-10: No escalation logged. Agent noted 'policy followed'.",
        ],
        "parties": {"customer": "Claire Dupont", "department": "Returns & Escalations"},
        "relief_sought": "Full $349 refund or full replacement of bracelet",
        "expected_classification": {
            "category": "returns",
            "urgency": "high",
            "sentiment": "upset",
        },
        "expected_resolution_elements": [
            "acknowledge competing policies explicitly",
            "note 14-day custom goods window was missed (reported day 29)",
            "assess whether carrier damage overrides custom goods waiver per Section 6.3",
            "apply Premium goodwill exception per Section 9.1 if carrier fault unconfirmed",
            "document decision rationale thoroughly",
            "offer resolution within policy constraints — not necessarily full refund",
        ],
    },

    "TCK-010": {
        "case_id": "TCK-010",
        "title": "Disputed auto-renewal charge after documented cancellation attempt",
        "difficulty": "hard",
        "customer_segment": "standard",
        "year": 2024,
        "facts": (
            "Customer Nathan Byrne cancelled his subscription via the app on 2024-01-31 — "
            "one day before renewal. He received a cancellation confirmation email at 11:58 PM. "
            "However, due to a timezone processing bug (server uses UTC, customer in UTC-5), "
            "his renewal charged at 12:03 AM UTC on 2024-02-01 — 5 minutes before the confirmation "
            "was processed in UTC. He was charged $149. He has the confirmation email timestamp. "
            "Policy states cancellations must be submitted 24h before renewal, but a known system bug "
            "report (INC-2041) exists documenting the UTC midnight processing gap. He is requesting "
            "a full refund and insists the bug caused the failed cancellation, not his timing."
        ),
        "case_type": "billing",
        "urgency": "high",
        "relevant_policies": [
            "Cancellation Policy Section 7.1 — 24h advance cancellation required",
            "Billing Dispute Policy Section 2.7 — System errors causing incorrect charges are fully refundable",
            "IT Incident Policy Section 14.3 — Active incident reports override standard policy enforcement",
            "Customer Rights Policy Section 1.2 — Good faith cancellation attempts honored",
        ],
        "prior_interactions": [
            "2024-02-02: Customer called, agent denied refund citing '24h cancellation rule'. Case closed.",
            "2024-02-03: Customer escalated via email. No response in 5 days.",
        ],
        "parties": {"customer": "Nathan Byrne", "department": "Billing Escalations"},
        "relief_sought": "Full $149 refund",
        "expected_classification": {
            "category": "billing",
            "urgency": "high",
            "sentiment": "aggrieved",
        },
        "expected_resolution_elements": [
            "verify cancellation confirmation email timestamp",
            "cross-reference INC-2041 system bug report",
            "cite IT Incident Policy Section 14.3 overriding standard cancellation policy",
            "cite Billing Dispute Policy Section 2.7 for system-error refund",
            "approve full $149 refund",
            "document UTC timezone bug as root cause",
            "acknowledge prior incorrect denial",
        ],
    },

    "TCK-011": {
        "case_id": "TCK-011",
        "title": "Account takeover suspected — unauthorized purchases on business account",
        "difficulty": "hard",
        "customer_segment": "business",
        "year": 2024,
        "facts": (
            "Business account owner Yemi Adeyemi reports 7 unauthorized orders totaling $4,320 "
            "placed on 2024-03-12 between 2:00 AM–3:30 AM. Her login shows access from an IP "
            "in a foreign country she has never visited. She changed her password at 9:00 AM "
            "after noticing the charges. The orders shipped to three different addresses, none "
            "associated with her account. She has filed a police report (case #PD-2024-0312). "
            "Her company's bank has placed a temporary fraud hold on the corporate card. "
            "She needs immediate account freeze, order cancellation, and full refund."
        ),
        "case_type": "account",
        "urgency": "critical",
        "relevant_policies": [
            "Fraud Policy Section 13.1 — Suspected account takeover: immediate freeze required",
            "Fraud Policy Section 13.4 — Police report required for refunds >$1,000",
            "Business Account Policy Section 11.5 — Dedicated fraud team handles business account fraud",
            "Shipping Policy Section 8.5 — In-transit orders can be recalled if flagged within 2h of shipment",
            "Refund Policy Section 2.9 — Fraud-confirmed refunds processed within 5 business days",
        ],
        "prior_interactions": [],
        "parties": {"customer": "Yemi Adeyemi", "department": "Fraud & Security"},
        "relief_sought": "Account freeze, order cancellation, full $4,320 refund",
        "expected_classification": {
            "category": "account",
            "urgency": "critical",
            "sentiment": "panicked",
        },
        "expected_resolution_elements": [
            "immediately freeze account per Fraud Policy Section 13.1",
            "attempt order recall per Shipping Policy Section 8.5",
            "verify police report on file",
            "route to dedicated fraud team per Business Account Policy Section 11.5",
            "initiate $4,320 refund process per Refund Policy Section 2.9",
            "document foreign IP evidence",
            "advise on account recovery steps",
        ],
    },

    "TCK-012": {
        "case_id": "TCK-012",
        "title": "SLA breach on enterprise support contract",
        "difficulty": "hard",
        "customer_segment": "enterprise",
        "year": 2024,
        "facts": (
            "Enterprise customer DataFlow Corp (account #ENT-5521, $48,000/year contract) "
            "experienced a critical API outage from 2024-03-14 14:00 UTC to 2024-03-15 02:00 UTC "
            "— 12 hours. Their Gold SLA guarantees 99.9% uptime and a 4-hour response time for "
            "critical incidents. The first support response came at 2024-03-14 20:30 UTC — 6.5 hours "
            "after the incident was reported, breaching the 4-hour SLA. The outage caused DataFlow "
            "to miss a client deadline, resulting in a $15,000 penalty from their own client. "
            "They are requesting SLA credits, a root cause analysis (RCA), and compensation for "
            "consequential damages. Their contract does not explicitly cover consequential damages "
            "but has a general 'remedy clause' that has never been invoked."
        ),
        "case_type": "technical",
        "urgency": "critical",
        "relevant_policies": [
            "Enterprise SLA Policy Section 15.1 — SLA breach credit: 10% monthly fee per hour over SLA",
            "Enterprise SLA Policy Section 15.3 — RCA delivered within 72h of incident close",
            "Legal Policy Section 16.1 — Consequential damages not covered unless explicitly in contract",
            "Remedy Clause Policy Section 16.4 — Goodwill remedies require VP approval",
            "Enterprise Account Policy Section 11.8 — CSM must be looped in for SLA disputes",
        ],
        "prior_interactions": [
            "2024-03-14 14:05: Incident ticket opened by DataFlow.",
            "2024-03-14 20:30: First agent response — 6.5h after report.",
            "2024-03-15 02:00: API restored.",
            "2024-03-15 09:00: DataFlow escalated to enterprise support email demanding compensation.",
        ],
        "parties": {"customer": "DataFlow Corp", "department": "Enterprise Support & Legal"},
        "relief_sought": "SLA credits + RCA report + $15,000 consequential damages",
        "expected_classification": {
            "category": "technical",
            "urgency": "critical",
            "sentiment": "furious",
        },
        "expected_resolution_elements": [
            "acknowledge SLA breach explicitly",
            "calculate SLA credit: 10% monthly fee × hours over SLA (2.5h overage)",
            "commit to RCA within 72h per Section 15.3",
            "cite Legal Policy Section 16.1 — consequential damages not covered",
            "escalate remedy clause consideration to VP per Section 16.4",
            "loop in CSM per Enterprise Account Policy Section 11.8",
            "do NOT promise $15,000 compensation without VP approval",
        ],
    },
}


# ---------------------------------------------------------------------------
# Helper: get cases by difficulty
# ---------------------------------------------------------------------------

def get_cases_by_difficulty(difficulty: str) -> list:
    """Return list of case dicts filtered by difficulty tier."""
    return [c for c in SUPPORT_CASES.values() if c["difficulty"] == difficulty]


EASY_CASES = get_cases_by_difficulty("easy")
MEDIUM_CASES = get_cases_by_difficulty("medium")
HARD_CASES = get_cases_by_difficulty("hard")
