"""
support_grader.py — Deterministic weighted grader for CustomerSupport OpenEnv.

Grading uses regex pattern matching (NOT simple substring search) to prevent
keyword-stuffing exploits. Each task type has its own rubric with weighted criteria.

grade(response, case, task_type) -> float in [0.0, 1.0]
"""

from __future__ import annotations

import re
from typing import Dict, Any


# ---------------------------------------------------------------------------
# Regex helpers
# ---------------------------------------------------------------------------

def _regex_match(pattern: str, text: str, flags: int = re.IGNORECASE) -> bool:
    """
    Return True if the regex pattern finds a match in text.
    Uses word boundaries where appropriate to prevent substring abuse.
    """
    try:
        return bool(re.search(pattern, text, flags))
    except re.error:
        return False


def _count_sentences(text: str) -> int:
    """Approximate sentence count using punctuation heuristics."""
    sentences = re.split(r'[.!?]+', text.strip())
    return sum(1 for s in sentences if len(s.strip()) > 10)


# ---------------------------------------------------------------------------
# Triage grader (Easy) — ticket_triage task
# Weights: category=50%, sentiment=20%, urgency=20%, reasoning=10%
# ---------------------------------------------------------------------------

# Map of canonical categories to regex patterns (boundary-enforced)
CATEGORY_PATTERNS: Dict[str, str] = {
    "billing":   r'\b(billing|charged?|invoice|payment|overcharg|charge)\b',
    "technical": r'\b(technical|tech\s+support|system|bug|error|outage|access|login|password|2fa|auth)\b',
    "shipping":  r'\b(shipping|shipment|delivery|transit|courier|parcel|package|dispatch)\b',
    "returns":   r'\b(return|refund|replacement|exchange|send\s+back)\b',
    "account":   r'\b(account|subscription|cancel|plan|profile|upgrade|downgrade|access)\b',
}

SENTIMENT_PATTERNS: Dict[str, str] = {
    "frustrated": r'\b(frustrat|annoy|upset|dissatisfi|disappoint)\b',
    "anxious":    r'\b(anxious|worried|urgent|stress|concern|nervous)\b',
    "disappointed": r'\b(disappoint|let\s+down|expect\s+better|sad)\b',
    "confused":   r'\b(confus|unclear|uncertain|misunderstand|mistake)\b',
    "angry":      r'\b(angry|furious|livid|outrag|enrag)\b',
    "stressed":   r'\b(stress|overwhelm|pressure|panic)\b',
    "aggrieved":  r'\b(aggriev|wrong|unfair|injustice|unjust|deceiv)\b',
    "panicked":   r'\b(panic|emergency|fraud|stolen|hacked|compromis)\b',
    "furious":    r'\b(furious|outrag|unacceptable|disgrace|escalate)\b',
    "upset":      r'\b(upset|unhappy|dissatisfi|frustrat|annoy)\b',
}

URGENCY_PATTERNS: Dict[str, str] = {
    "low":      r'\b(low\s+urgency|low\s+priority|no\s+rush|not\s+urgent|routine)\b',
    "medium":   r'\b(medium\s+urgency|medium\s+priority|moderate\s+urgency|standard\s+priority)\b',
    "high":     r'\b(high\s+urgency|high\s+priority|urgent|time.sensitive|asap)\b',
    "critical": r'\b(critical|critical\s+urgency|critical\s+priority|emergency|immediate\s+action)\b',
}


def _grade_triage(response: str, case: Dict[str, Any]) -> float:
    """
    Grade a triage response.
    Weights: category=50%, sentiment=20%, urgency=20%, reasoning=10%
    """
    score = 0.0
    text = response.lower()

    expected = case.get("expected_classification", {})
    expected_category  = expected.get("category", "").lower()
    expected_sentiment = expected.get("sentiment", "").lower()
    expected_urgency   = expected.get("urgency", "").lower()

    # --- Category (50%) ---
    category_pattern = CATEGORY_PATTERNS.get(expected_category, r'\b' + re.escape(expected_category) + r'\b')
    if _regex_match(category_pattern, text):
        # Penalize if multiple conflicting categories appear (keyword stuffing)
        other_categories = [k for k in CATEGORY_PATTERNS if k != expected_category]
        stuffing_count = sum(
            1 for k in other_categories if _regex_match(CATEGORY_PATTERNS[k], text)
        )
        if stuffing_count >= 3:
            score += 0.15  # heavy penalty for listing all categories
        elif stuffing_count >= 2:
            score += 0.30
        else:
            score += 0.50
    
    # --- Sentiment (20%) ---
    sentiment_pattern = SENTIMENT_PATTERNS.get(expected_sentiment, r'\b' + re.escape(expected_sentiment) + r'\b')
    if _regex_match(sentiment_pattern, text):
        score += 0.20

    # --- Urgency (20%) ---
    urgency_pattern = URGENCY_PATTERNS.get(expected_urgency, r'\b' + re.escape(expected_urgency) + r'\b')
    if _regex_match(urgency_pattern, text):
        # Same stuffing check for urgency levels
        all_urgency = [k for k in URGENCY_PATTERNS if k != expected_urgency]
        urgency_stuffing = sum(
            1 for k in all_urgency if _regex_match(URGENCY_PATTERNS[k], text)
        )
        if urgency_stuffing >= 3:
            score += 0.05
        else:
            score += 0.20

    # --- Reasoning (10%): at least 2 sentences with substantive content ---
    if _count_sentences(response) >= 2:
        score += 0.10

    return min(score, 1.0)


# ---------------------------------------------------------------------------
# Retrieval grader (Medium) — info_retrieval task
# Weights: data_retrieved=40%, policy_cited=25%, facts_addressed=20%, reasoning=15%
# ---------------------------------------------------------------------------

def _grade_retrieval(response: str, case: Dict[str, Any]) -> float:
    """
    Grade an info retrieval response.
    Weights: data_retrieved=40%, policy_cited=25%, facts_addressed=20%, reasoning_chain=15%
    """
    score = 0.0
    text = response.lower()

    # --- Data retrieved (40%): case_id or order number present ---
    case_id = case.get("case_id", "").lower()
    # Also look for order IDs buried in facts
    order_id_match = re.search(r'#?(ord-\d+|order\s*#?\s*\d+)', case.get("facts", "").lower())
    order_id = order_id_match.group(0) if order_id_match else ""

    data_score = 0.0
    if case_id and _regex_match(re.escape(case_id), text):
        data_score += 0.20
    if order_id and _regex_match(re.escape(order_id.replace("#", "").strip()), text):
        data_score += 0.20
    # Partial credit: any structured data reference
    if _regex_match(r'\b(order|ticket|case|account|record|system|database)\b.*\b(shows?|confirms?|indicates?|found|retrieved)\b', text):
        data_score = max(data_score, 0.20)
    score += min(data_score, 0.40)

    # --- Policy cited (25%): mentions a specific policy section ---
    policies = case.get("relevant_policies", [])
    policy_hits = 0
    for policy in policies:
        # Extract the key part of the policy name (first ~3 words)
        key = re.sub(r'section\s*[\d.]+.*', '', policy.lower()).strip()
        key_words = key.split()[:3]
        if len(key_words) >= 2:
            pattern = r'\b' + r'\W+'.join(re.escape(w) for w in key_words[:2]) + r'\b'
            if _regex_match(pattern, text):
                policy_hits += 1
    # Also award for generic policy section references
    if _regex_match(r'\bsection\s+\d+[\d.]*\b', text):
        policy_hits = max(policy_hits, 1)
    if policy_hits >= 2:
        score += 0.25
    elif policy_hits == 1:
        score += 0.15

    # --- Facts addressed (20%): key facts from the case appear in response ---
    facts_text = case.get("facts", "").lower()
    # Extract key nouns/entities from facts (customer name, dollar amounts, dates)
    customer_name = case.get("parties", {}).get("customer", "").lower().split()[0]
    dollar_amounts = re.findall(r'\$[\d,]+(?:\.\d{2})?', facts_text)
    
    facts_score = 0.0
    if customer_name and _regex_match(re.escape(customer_name), text):
        facts_score += 0.10
    if dollar_amounts:
        for amt in dollar_amounts[:2]:
            amt_clean = re.escape(amt.replace("$", "").replace(",", ""))
            if _regex_match(r'\$?' + amt_clean, text):
                facts_score += 0.05
    score += min(facts_score, 0.20)

    # --- Reasoning chain (15%): structured multi-step reasoning ---
    reasoning_indicators = [
        r'\b(therefore|because|since|as\s+a\s+result|consequently|this\s+means)\b',
        r'\b(first|second|third|additionally|furthermore|however|therefore)\b',
        r'\b(step\s+\d|point\s+\d|\d+[\.)]\s)',
    ]
    reasoning_hits = sum(1 for p in reasoning_indicators if _regex_match(p, text))
    if reasoning_hits >= 2 and _count_sentences(response) >= 3:
        score += 0.15
    elif reasoning_hits >= 1:
        score += 0.08

    return min(score, 1.0)


# ---------------------------------------------------------------------------
# Resolution grader (Hard) — ticket_resolution task
# Weights: elements=40%, policy_cited=20%, relief_addressed=20%, format=10%, word_count=10%
# ---------------------------------------------------------------------------

def _grade_resolution(response: str, case: Dict[str, Any]) -> float:
    """
    Grade a full resolution response.
    Weights: resolution_elements=40%, policy_cited=20%, relief_addressed=20%,
             structured_format=10%, word_count=10%
    """
    score = 0.0
    text = response.lower()

    # --- Resolution elements (40%): check expected resolution elements ---
    expected_elements = case.get("expected_resolution_elements", [])
    if expected_elements:
        element_hits = 0
        for element in expected_elements:
            # Build a flexible pattern from first 3 meaningful words
            words = [w for w in element.lower().split() if len(w) > 3][:3]
            if words:
                pattern = r'\b' + r'\W{0,10}'.join(re.escape(w) for w in words[:2]) + r'\b'
                if _regex_match(pattern, text):
                    element_hits += 1
        ratio = element_hits / len(expected_elements)
        score += ratio * 0.40

    # --- Policy cited (20%) ---
    policies = case.get("relevant_policies", [])
    policy_hits = 0
    for policy in policies:
        key = re.sub(r'section\s*[\d.]+.*', '', policy.lower()).strip()
        key_words = [w for w in key.split() if len(w) > 3][:2]
        if key_words:
            pattern = r'\b' + r'\W+'.join(re.escape(w) for w in key_words) + r'\b'
            if _regex_match(pattern, text):
                policy_hits += 1
    if _regex_match(r'\bsection\s+\d+[\d.]*\b', text):
        policy_hits = max(policy_hits, 1)
    if policy_hits >= 3:
        score += 0.20
    elif policy_hits == 2:
        score += 0.14
    elif policy_hits == 1:
        score += 0.08

    # --- Relief addressed (20%): directly addresses what customer wants ---
    relief = case.get("relief_sought", "").lower()
    relief_words = [w for w in relief.split() if len(w) > 3][:4]
    relief_hits = sum(1 for w in relief_words if _regex_match(re.escape(w), text))
    if relief_hits >= 3:
        score += 0.20
    elif relief_hits >= 2:
        score += 0.12
    elif relief_hits >= 1:
        score += 0.06

    # --- Structured format (10%): headers, numbered steps, or clear sections ---
    format_patterns = [
        r'^(#{1,3}\s|\*\*[A-Z]|\d+\.\s)',        # markdown headers or numbered list
        r'\b(recommendation|summary|action|resolution|next\s+steps?)\b',
        r'(?m)^[-*•]\s+\w',                       # bullet points
    ]
    format_hits = sum(1 for p in format_patterns if _regex_match(p, response, re.MULTILINE))
    if format_hits >= 2:
        score += 0.10
    elif format_hits == 1:
        score += 0.05

    # --- Word count (10%): substantive response (≥100 words) ---
    word_count = len(response.split())
    if word_count >= 150:
        score += 0.10
    elif word_count >= 100:
        score += 0.07
    elif word_count >= 50:
        score += 0.03

    return min(score, 1.0)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def grade(response: str, case: Dict[str, Any], task_type: str) -> float:
    """
    Grade an agent response for the given task type.

    Args:
        response:  The agent's textual response string.
        case:      The full support case dict from support_cases.py.
        task_type: One of 'ticket_triage', 'info_retrieval', 'ticket_resolution'.

    Returns:
        float in [0.0, 1.0] — deterministic; same input always yields same score.
    """
    if not response or not response.strip():
        return 0.0

    # Enforce hard character limit before grading
    response = response[:5000]

    task_dispatch = {
        "ticket_triage":      _grade_triage,
        "info_retrieval":     _grade_retrieval,
        "ticket_resolution":  _grade_resolution,
    }

    grader_fn = task_dispatch.get(task_type)
    if grader_fn is None:
        return 0.0

    return round(grader_fn(response, case), 4)
