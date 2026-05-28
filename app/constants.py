from enum import StrEnum


class InterlocutorRole(StrEnum):
    PATIENT = "patient"
    LABORATORY = "laboratory"
    PHARMACEUTICAL = "pharmaceutical"
    SECRETARY = "secretary"
    RESIDENT = "resident"
    UNKNOWN = "unknown"


class UrgencyLevel(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class MessageStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    AUTO_SENT = "auto_sent"
    FAILED = "failed"


URGENCY_ORDER = {
    UrgencyLevel.CRITICAL: 0,
    UrgencyLevel.HIGH: 1,
    UrgencyLevel.MEDIUM: 2,
    UrgencyLevel.LOW: 3,
}

ROLE_LABELS = {
    InterlocutorRole.PATIENT: "Paciente",
    InterlocutorRole.LABORATORY: "Laboratório",
    InterlocutorRole.PHARMACEUTICAL: "Farmacêutica",
    InterlocutorRole.SECRETARY: "Secretária",
    InterlocutorRole.RESIDENT: "Residente",
    InterlocutorRole.UNKNOWN: "Desconhecido",
}

URGENCY_LABELS = {
    UrgencyLevel.CRITICAL: "Crítica",
    UrgencyLevel.HIGH: "Alta",
    UrgencyLevel.MEDIUM: "Média",
    UrgencyLevel.LOW: "Baixa",
}
