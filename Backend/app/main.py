# Forced reload 3
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.db.session import init_db
from app.api import routes_problems, routes_chat, routes_history

app = FastAPI(
    title="OR Tutor API",
    description="Backend de cálculo (Investigación Operativa) + tutor socrático con IA.",
    version="0.1.0",
)

ALLOWED_ORIGINS = [settings.frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """
    Red de seguridad: cualquier excepción NO controlada explícitamente en
    una ruta (ej. la base de datos caída, un bug) igual debe volver con
    los headers CORS puestos. Sin este handler, Starlette responde el 500
    "por fuera" del CORSMiddleware y el navegador lo reporta como un error
    de CORS, ocultando el error real (ver traceback en la consola del
    servidor, que sigue imprimiéndose igual).
    """
    origin = request.headers.get("origin")
    headers = {}
    if origin in ALLOWED_ORIGINS:
        headers["Access-Control-Allow-Origin"] = origin
        headers["Access-Control-Allow-Credentials"] = "true"
    return JSONResponse(
        status_code=500,
        content={"detail": f"Error interno no controlado: {exc}"},
        headers=headers,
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
