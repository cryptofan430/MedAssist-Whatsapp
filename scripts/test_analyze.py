"""Quick local test without WhatsApp — analyzes sample messages."""

import asyncio

from app.constants import InterlocutorRole
from app.services.ai_analyzer import analyzer

SAMPLES = [
    ("Maria Silva", InterlocutorRole.PATIENT, "Doutor, estou com dor no peito forte e falta de ar desde ontem."),
    ("Lab Central", InterlocutorRole.LABORATORY, "Resultado do hemograma do paciente João — Hb 6.2, favor avaliar."),
    ("Rep Pfizer", InterlocutorRole.PHARMACEUTICAL, "Bom dia! Posso agendar visita para apresentar novo medicamento?"),
    ("Ana Secretária", InterlocutorRole.SECRETARY, "Paciente cancelou consulta de amanhã às 14h, reagendar?"),
    ("Dr. Lucas Residente", InterlocutorRole.RESIDENT, "Paciente do leito 12 com febre 39°C pós-op, como proceder?"),
]


async def main() -> None:
    for name, role, text in SAMPLES:
        print("\n" + "=" * 60)
        print(f"From: {name} ({role})")
        print(f"Message: {text}")
        result = await analyzer.analyze(text, sender_name=name, known_role=role)
        print(f"  Urgency: {result.urgency} | Score: {result.priority_score}")
        print(f"  Summary: {result.summary}")
        print(f"  Suggested: {result.suggested_reply}")


if __name__ == "__main__":
    asyncio.run(main())
