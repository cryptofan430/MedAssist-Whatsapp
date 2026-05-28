import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_db
from app.models.database import Contact, Message
from app.schemas import (
    AnalyzeRequest,
    ApproveRequest,
    ContactCreate,
    ContactOut,
    MessageOut,
)
from app.services.ai_analyzer import analyzer
from app.services.message_processor import approve_and_send, process_incoming_message, reject_message
from app.services.priority import sort_key_for_message

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health")
async def health():
    return {"status": "ok", "whatsapp_configured": bool(settings.whatsapp_access_token)}


@router.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(alias="hub.mode", default=""),
    hub_verify_token: str = Query(alias="hub.verify_token", default=""),
    hub_challenge: str = Query(alias="hub.challenge", default=""),
):
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_verify_token:
        return PlainTextResponse(hub_challenge)
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/webhook")
async def receive_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    payload = await request.json()
    logger.info("Webhook received: %s", payload.get("object"))

    if payload.get("object") != "whatsapp_business_account":
        return {"status": "ignored"}

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                if msg.get("type") != "text":
                    continue
                phone = msg.get("from", "")
                text = msg.get("text", {}).get("body", "")
                msg_id = msg.get("id", "")
                contact_info = value.get("contacts", [{}])
                name = contact_info[0].get("profile", {}).get("name", "") if contact_info else ""

                try:
                    await process_incoming_message(
                        db,
                        whatsapp_message_id=msg_id,
                        sender_phone=phone,
                        body=text,
                        sender_name=name,
                    )
                except ValueError as exc:
                    if str(exc) == "duplicate_message":
                        continue
                    logger.exception("Failed to process message %s", msg_id)

    return {"status": "ok"}


@router.get("/api/messages", response_model=list[MessageOut])
async def list_messages(
    status: str | None = None,
    urgency: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(Message)
    if status:
        query = query.where(Message.status == status)
    if urgency:
        query = query.where(Message.urgency == urgency)
    result = await db.execute(query)
    messages = list(result.scalars().all())
    messages.sort(
        key=lambda m: sort_key_for_message(
            m.priority_score,
            m.urgency,
            m.received_at.timestamp() if m.received_at else 0,
        )
    )
    return messages


@router.get("/api/messages/{message_id}", response_model=MessageOut)
async def get_message(message_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Message).where(Message.id == message_id))
    message = result.scalar_one_or_none()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    return message


@router.post("/api/messages/{message_id}/approve", response_model=MessageOut)
async def approve_message(
    message_id: int,
    body: ApproveRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        return await approve_and_send(db, message_id, reply=body.reply)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/messages/{message_id}/reject", response_model=MessageOut)
async def reject_message_route(message_id: int, db: AsyncSession = Depends(get_db)):
    try:
        return await reject_message(db, message_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/contacts", response_model=list[ContactOut])
async def list_contacts(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Contact).order_by(Contact.name))
    return result.scalars().all()


@router.post("/api/contacts", response_model=ContactOut)
async def create_contact(body: ContactCreate, db: AsyncSession = Depends(get_db)):
    phone = body.phone.lstrip("+")
    existing = await db.execute(select(Contact).where(Contact.phone == phone))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Contact already exists")
    contact = Contact(
        phone=phone,
        name=body.name,
        role=body.role.value,
        notes=body.notes,
    )
    db.add(contact)
    await db.commit()
    await db.refresh(contact)
    return contact


@router.post("/api/analyze")
async def analyze_text(body: AnalyzeRequest):
    return await analyzer.analyze(
        body.text,
        sender_name=body.sender_name,
        known_role=body.sender_role,
    )
