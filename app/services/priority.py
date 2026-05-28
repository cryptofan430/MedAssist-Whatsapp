from app.constants import URGENCY_ORDER, InterlocutorRole, UrgencyLevel

ROLE_WEIGHT: dict[InterlocutorRole, float] = {
    InterlocutorRole.PATIENT: 30,
    InterlocutorRole.RESIDENT: 25,
    InterlocutorRole.LABORATORY: 20,
    InterlocutorRole.SECRETARY: 15,
    InterlocutorRole.PHARMACEUTICAL: 5,
    InterlocutorRole.UNKNOWN: 10,
}

URGENCY_WEIGHT: dict[UrgencyLevel, float] = {
    UrgencyLevel.CRITICAL: 70,
    UrgencyLevel.HIGH: 50,
    UrgencyLevel.MEDIUM: 30,
    UrgencyLevel.LOW: 10,
}


def compute_priority_score(role: InterlocutorRole, urgency: UrgencyLevel) -> float:
    """Higher score = more urgent. Range roughly 15–100."""
    return min(100.0, ROLE_WEIGHT.get(role, 10) + URGENCY_WEIGHT.get(urgency, 30))


def sort_key_for_message(priority_score: float, urgency: str, received_ts: float) -> tuple:
    """Sort: higher priority first, then older messages within same band."""
    urgency_rank = URGENCY_ORDER.get(UrgencyLevel(urgency), 2)
    return (-priority_score, urgency_rank, received_ts)
