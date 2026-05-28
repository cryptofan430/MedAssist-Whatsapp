import json
import logging
from typing import Any

from openai import AsyncOpenAI

from app.config import settings
from app.constants import InterlocutorRole, UrgencyLevel
from app.schemas import AnalysisResult

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an AI assistant for a medical doctor managing WhatsApp communications.
Analyze incoming messages and help prioritize and draft responses.

Interlocutor types:
- patient: patients asking about symptoms, appointments, prescriptions, results, follow-ups
- laboratory: lab staff about test results, sample status, requisitions
- pharmaceutical: pharma reps about samples, products, visits (usually low priority)
- secretary: clinic admin, scheduling, logistics
- resident: medical residents with clinical questions, handoffs, coverage
- unknown: cannot determine

Urgency levels:
- critical: life-threatening symptoms, emergencies, severe acute conditions
- high: urgent clinical need, abnormal critical results, time-sensitive requests
- medium: routine clinical/admin matters within normal workflow
- low: informational, marketing, non-urgent admin, FYI messages

Rules for suggested replies:
- Professional, empathetic, concise Portuguese (Brazil) unless message is clearly in another language
- Never provide definitive diagnosis or prescribe medication without doctor review
- For critical/high urgency patient messages: acknowledge concern, advise seeking emergency care if appropriate, say doctor will respond soon
- For labs: confirm receipt, request clarification if needed
- For pharma: polite but brief, defer to doctor's schedule
- For secretary/resident: collaborative professional tone
- Keep replies under 500 characters when possible

Respond ONLY with valid JSON matching this schema:
{
  "interlocutor_role": "patient|laboratory|pharmaceutical|secretary|resident|unknown",
  "urgency": "critical|high|medium|low",
  "intent": "short intent label",
  "summary": "one sentence summary in Portuguese",
  "suggested_reply": "draft WhatsApp reply",
  "reasoning": "brief internal reasoning for classification"
}"""


class AIAnalyzer:
    def __init__(self) -> None:
        kwargs: dict[str, Any] = {"api_key": settings.openai_api_key}
        if settings.openai_base_url:
            kwargs["base_url"] = settings.openai_base_url
        self.client = AsyncOpenAI(**kwargs)
        self.model = settings.openai_model

    async def analyze(
        self,
        text: str,
        *,
        sender_name: str = "Unknown",
        known_role: InterlocutorRole | None = None,
        contact_notes: str = "",
    ) -> AnalysisResult:
        role_hint = f"Known contact role: {known_role.value}" if known_role else "Contact role: unknown"
        notes_hint = f"Contact notes: {contact_notes}" if contact_notes else ""

        user_content = f"""Message from: {sender_name}
{role_hint}
{notes_hint}

Message:
{text}"""

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_content},
                ],
                response_format={"type": "json_object"},
                temperature=0.3,
            )
            raw = response.choices[0].message.content or "{}"
            data = json.loads(raw)
        except Exception:
            logger.exception("AI analysis failed, using fallback")
            return self._fallback(text, known_role)

        role = self._parse_role(data.get("interlocutor_role"), known_role)
        urgency = self._parse_urgency(data.get("urgency"))

        from app.services.priority import compute_priority_score

        score = compute_priority_score(role, urgency)

        return AnalysisResult(
            interlocutor_role=role,
            urgency=urgency,
            intent=str(data.get("intent", "general")),
            summary=str(data.get("summary", text[:120])),
            suggested_reply=str(data.get("suggested_reply", "")),
            priority_score=score,
            reasoning=str(data.get("reasoning", "")),
        )

    def _parse_role(self, value: Any, known: InterlocutorRole | None) -> InterlocutorRole:
        if known and known != InterlocutorRole.UNKNOWN:
            return known
        try:
            return InterlocutorRole(str(value))
        except ValueError:
            return InterlocutorRole.UNKNOWN

    def _parse_urgency(self, value: Any) -> UrgencyLevel:
        try:
            return UrgencyLevel(str(value))
        except ValueError:
            return UrgencyLevel.MEDIUM

    def _fallback(self, text: str, known_role: InterlocutorRole | None) -> AnalysisResult:
        from app.services.priority import compute_priority_score

        role = known_role or InterlocutorRole.UNKNOWN
        urgency = UrgencyLevel.MEDIUM
        lower = text.lower()
        critical_kw = ("emergência", "emergencia", "infarto", "desmaio", "sangramento", "não consigo respirar", "nao consigo respirar")
        if any(k in lower for k in critical_kw):
            urgency = UrgencyLevel.CRITICAL

        return AnalysisResult(
            interlocutor_role=role,
            urgency=urgency,
            intent="unclassified",
            summary=text[:120],
            suggested_reply="Olá, recebi sua mensagem. O Dr(a). retornará em breve. Se for emergência, procure atendimento imediato.",
            priority_score=compute_priority_score(role, urgency),
            reasoning="AI unavailable — keyword fallback",
        )


analyzer = AIAnalyzer()
