from datetime import datetime

from pydantic import BaseModel, Field

from app.constants import InterlocutorRole, MessageStatus, UrgencyLevel


class ContactCreate(BaseModel):
    phone: str = Field(..., description="E.164 without +, e.g. 5511999999999")
    name: str = ""
    role: InterlocutorRole = InterlocutorRole.UNKNOWN
    notes: str = ""


class ContactOut(BaseModel):
    id: int
    phone: str
    name: str
    role: str
    notes: str
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageOut(BaseModel):
    id: int
    whatsapp_message_id: str
    sender_phone: str
    sender_name: str
    body: str
    received_at: datetime
    interlocutor_role: str
    urgency: str
    intent: str
    summary: str
    priority_score: float
    suggested_reply: str
    final_reply: str
    status: str
    processed_at: datetime | None
    replied_at: datetime | None

    model_config = {"from_attributes": True}


class ApproveRequest(BaseModel):
    reply: str | None = None


class AnalyzeRequest(BaseModel):
    text: str
    sender_name: str = "Unknown"
    sender_role: InterlocutorRole | None = None


class AnalysisResult(BaseModel):
    interlocutor_role: InterlocutorRole
    urgency: UrgencyLevel
    intent: str
    summary: str
    suggested_reply: str
    priority_score: float
    reasoning: str = ""


class WhatsAppWebhookPayload(BaseModel):
    object: str | None = None
    entry: list | None = None
