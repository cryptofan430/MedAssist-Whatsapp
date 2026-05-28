import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.constants import InterlocutorRole, MessageStatus, UrgencyLevel
from app.models.database import Contact, Message
from app.services.ai_analyzer import analyzer
from app.services.whatsapp import whatsapp_client

logger = logging.getLogger(__name__)


async def get_contact(session: AsyncSession, phone: str) -> Contact | None:
    result = await session.execute(select(Contact).where(Contact.phone == phone))
    return result.scalar_one_or_none()


async def process_incoming_message(
    session: AsyncSession,
    *,
    whatsapp_message_id: str,
    sender_phone: str,
    body: str,
    sender_name: str = "",
) -> Message:
    existing = await session.execute(
        select(Message).where(Message.whatsapp_message_id == whatsapp_message_id)
    )
    if existing.scalar_one_or_none():
        raise ValueError("duplicate_message")

    contact = await get_contact(session, sender_phone)
    known_role = InterlocutorRole(contact.role) if contact else None
    contact_name = contact.name if contact else sender_name
    contact_notes = contact.notes if contact else ""

    analysis = await analyzer.analyze(
        body,
        sender_name=contact_name or sender_name,
        known_role=known_role,
        contact_notes=contact_notes,
    )

    message = Message(
        whatsapp_message_id=whatsapp_message_id,
        sender_phone=sender_phone,
        sender_name=contact_name or sender_name,
        body=body,
        interlocutor_role=analysis.interlocutor_role.value,
        urgency=analysis.urgency.value,
        intent=analysis.intent,
        summary=analysis.summary,
        priority_score=analysis.priority_score,
        suggested_reply=analysis.suggested_reply,
        ai_raw_response=analysis.reasoning,
        processed_at=datetime.now(timezone.utc),
        status=MessageStatus.PENDING.value,
    )
    session.add(message)
    await session.commit()
    await session.refresh(message)

    await whatsapp_client.mark_as_read(whatsapp_message_id)

    if analysis.urgency in (UrgencyLevel.CRITICAL, UrgencyLevel.HIGH) and settings.urgent_alert_enabled:
        await _notify_doctor(message)

    if settings.auto_send_low_priority and analysis.urgency == UrgencyLevel.LOW:
        await approve_and_send(session, message.id, reply=analysis.suggested_reply, auto=True)

    return message


async def _notify_doctor(message: Message) -> None:
    if not settings.doctor_whatsapp_number:
        return
    alert = (
        f"⚠️ Mensagem {message.urgency.upper()}\n"
        f"De: {message.sender_name or message.sender_phone}\n"
        f"Tipo: {message.interlocutor_role}\n"
        f"Resumo: {message.summary}\n"
        f"Revise no painel: /api/messages/{message.id}"
    )
    await whatsapp_client.send_text(settings.doctor_whatsapp_number, alert)


async def approve_and_send(
    session: AsyncSession,
    message_id: int,
    *,
    reply: str | None = None,
    auto: bool = False,
) -> Message:
    result = await session.execute(select(Message).where(Message.id == message_id))
    message = result.scalar_one_or_none()
    if not message:
        raise ValueError("message_not_found")

    text = (reply or message.suggested_reply).strip()
    if not text:
        raise ValueError("empty_reply")

    send_result = await whatsapp_client.send_text(message.sender_phone, text)
    message.final_reply = text
    message.replied_at = datetime.now(timezone.utc)
    message.status = (
        MessageStatus.AUTO_SENT.value if auto else MessageStatus.APPROVED.value
    )
    if not send_result.get("ok"):
        message.status = MessageStatus.FAILED.value
    await session.commit()
    await session.refresh(message)
    return message


async def reject_message(session: AsyncSession, message_id: int) -> Message:
    result = await session.execute(select(Message).where(Message.id == message_id))
    message = result.scalar_one_or_none()
    if not message:
        raise ValueError("message_not_found")
    message.status = MessageStatus.REJECTED.value
    await session.commit()
    await session.refresh(message)
    return message
