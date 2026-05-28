# MedAssist WhatsApp — AI Response Assistant for Doctors

An intelligent WhatsApp assistant that analyzes incoming messages, classifies interlocutors, prioritizes by urgency, and suggests contextual responses — while keeping the doctor in control of every reply.

## Features

- **WhatsApp Business Cloud API** integration via webhooks
- **AI message analysis**: interlocutor type, urgency, intent, and summary
- **Smart prioritization**: critical patient messages surface first
- **Contextual response suggestions** tailored to each contact type
- **Doctor-in-the-loop**: review, edit, approve, or reject before sending
- **Contact registry**: map phone numbers to roles (patient, lab, pharma, secretary, resident)
- **REST API + simple dashboard** for message queue and approvals

## Interlocutor Types


| Type             | Examples                                          |
| ---------------- | ------------------------------------------------- |
| `patient`        | Symptoms, appointments, prescriptions, follow-ups |
| `laboratory`     | Results, sample status, requisitions              |
| `pharmaceutical` | Samples, rep visits, product info                 |
| `secretary`      | Scheduling, admin, clinic logistics               |
| `resident`       | Clinical questions, handoffs, coverage            |
| `unknown`        | Unregistered contacts                             |


## Urgency Levels

- **critical** — life-threatening, severe symptoms, emergencies
- **high** — urgent clinical need, time-sensitive results
- **medium** — routine clinical/admin within business hours
- **low** — informational, marketing, non-urgent admin

## Quick Start

### 1. Prerequisites

- Python 3.11+
- [Meta WhatsApp Business App](https://developers.facebook.com/docs/whatsapp/cloud-api/get-started)
- OpenAI API key (or compatible provider)

### 2. Install

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
copy .env.example .env   # then edit with your keys
```

### 3. Configure `.env`

See `.env.example` for all variables. Minimum required:

- `OPENAI_API_KEY`
- `WHATSAPP_ACCESS_TOKEN`
- `WHATSAPP_PHONE_NUMBER_ID`
- `WHATSAPP_VERIFY_TOKEN`
- `DOCTOR_WHATSAPP_NUMBER` (E.164, e.g. `5511999999999`)

### 4. Run

```bash
uvicorn app.main:app --reload --port 8000
```

Expose locally with [ngrok](https://ngrok.com/) for webhook testing:

```bash
ngrok http 8000
```

Set webhook URL in Meta Developer Console: `https://YOUR-NGROK/webhook`

### 5. Register contacts

```bash
curl -X POST http://localhost:8000/api/contacts \
  -H "Content-Type: application/json" \
  -d '{"phone": "5511888888888", "name": "Maria Silva", "role": "patient", "notes": "Diabetes follow-up"}'
```

## API Overview


| Method   | Endpoint                     | Description                               |
| -------- | ---------------------------- | ----------------------------------------- |
| GET      | `/`                          | Dashboard                                 |
| GET      | `/health`                    | Health check                              |
| GET/POST | `/webhook`                   | WhatsApp webhook                          |
| GET      | `/api/messages`              | List messages (filter by status, urgency) |
| GET      | `/api/messages/{id}`         | Message detail + AI analysis              |
| POST     | `/api/messages/{id}/approve` | Send suggested (or edited) reply          |
| POST     | `/api/messages/{id}/reject`  | Dismiss suggestion                        |
| GET/POST | `/api/contacts`              | Contact registry                          |
| POST     | `/api/analyze`               | Analyze text without WhatsApp             |


## Safety & Compliance

- **Never auto-sends clinical replies** without doctor approval (configurable via `AUTO_SEND_LOW_PRIORITY`).
- Store data locally; review LGPD/HIPAA requirements for your jurisdiction.
- AI suggestions are assistive only — not medical advice or diagnosis.
- Use official WhatsApp Business API; avoid unofficial libraries for production.

## Project Structure

```
app/
  main.py              # FastAPI app + routes
  config.py            # Settings from environment
  models/              # SQLAlchemy models
  services/
    ai_analyzer.py     # LLM classification & suggestions
    message_processor.py
    priority.py
    whatsapp.py        # Meta Cloud API client
  api/                 # REST routes
  templates/           # Dashboard HTML
```

## License

MIT — use responsibly in healthcare contexts.