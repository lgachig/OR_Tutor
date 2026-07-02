"""
Wrapper delgado sobre la API REST de Gemini (generateContent). Todo el
resto de app/ai/ (classifier.py, analysis.py, tutor.py) pasa por aquí
para hacer la llamada HTTP real, así la lógica de armar el payload y
leer errores vive en un solo lugar.

No usamos el SDK oficial (google-generativeai) para no agregar una
dependencia nueva: con urllib (stdlib) alcanza para un cliente REST
simple, igual que ya se hacía en el prototipo local (ver el histórico
de app/ai/local_ai.py antes de esta migración).
"""
from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.config import settings

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"


class MissingApiKeyError(RuntimeError):
    """Se lanza cuando no hay GEMINI_API_KEY configurada.

    A propósito NO hacemos fallback silencioso a datos inventados: si
    no hay forma de llamar a la IA real, la app debe decirlo claro en
    vez de resolver con supuestos/heurísticas de relleno.
    """


class GeminiAPIError(RuntimeError):
    """La API de Gemini respondió con un error HTTP o algo no parseable."""


def has_ai_configured() -> bool:
    return bool(settings.gemini_api_key)


def _require_api_key() -> str:
    if not settings.gemini_api_key:
        raise MissingApiKeyError(
            "Falta GEMINI_API_KEY. Copia Backend/.env.example a Backend/.env y coloca tu "
            "API key real (la consigues gratis en https://aistudio.google.com/apikey). "
            "Sin esto la aplicación no puede clasificar ni resolver ejercicios: no usamos "
            "datos de relleno ni heurísticas locales como sustituto."
        )
    return settings.gemini_api_key


def generate_content(
    *,
    system_instruction: str,
    contents: list[dict],
    tools: list[dict] | None = None,
    tool_config: dict | None = None,
    model: str | None = None,
    temperature: float = 0.2,
    max_output_tokens: int = 2000,
) -> dict:
    """
    Llama a POST /v1beta/models/{model}:generateContent y devuelve el
    JSON crudo de la respuesta (ya decodificado). Lanza MissingApiKeyError
    si no hay key, o GeminiAPIError si la API responde con un error.
    """
    api_key = _require_api_key()
    use_model = model or settings.gemini_model

    payload: dict = {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": contents,
        "generationConfig": {
            "temperature": temperature,
            "topP": 0.9,
            "maxOutputTokens": max_output_tokens,
        },
    }
    if tools:
        payload["tools"] = tools
    if tool_config:
        payload["tool_config"] = tool_config

    request = Request(
        f"{GEMINI_BASE_URL}/models/{use_model}:generateContent?key={api_key}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise GeminiAPIError(f"Gemini devolvió HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise GeminiAPIError(f"No se pudo contactar a Gemini: {exc}") from exc
    except (json.JSONDecodeError, TimeoutError, OSError) as exc:
        raise GeminiAPIError(f"Respuesta inesperada de Gemini: {exc}") from exc
