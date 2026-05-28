from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.routes import router
from app.constants import ROLE_LABELS, URGENCY_LABELS
from app.db import get_db, init_db
from app.models.database import Message

TEMPLATES_DIR = Path(__file__).parent / "templates"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="MedAssist WhatsApp",
    description="AI-powered WhatsApp assistant for doctors",
    version="0.1.0",
    lifespan=lifespan,
)

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
app.include_router(router)


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Message).where(Message.status == "pending"))
    messages = list(result.scalars().all())
    messages.sort(key=lambda m: -m.priority_score)

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "messages": messages,
            "role_labels": ROLE_LABELS,
            "urgency_labels": URGENCY_LABELS,
        },
    )
