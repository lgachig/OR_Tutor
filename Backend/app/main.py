from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db.session import init_db
from app.api import routes_problems, routes_chat, routes_history

app = FastAPI(
    title="OR Tutor API",
    description="Backend de cálculo (Investigación Operativa) + tutor socrático con IA.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/api/health")
def health():
    return {"status": "ok"}


app.include_router(routes_problems.router)
app.include_router(routes_chat.router)
app.include_router(routes_history.router)
