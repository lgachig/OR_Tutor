"""
Wrapper delgado sobre la API REST de Gemini (generateContent). Todo el
resto de app/ai/ (classifier.py, analysis.py, tutor.py) pasa por aquí
para hacer la llamada HTTP real, así la lógica de armar el payload y
leer errores vive en un solo lugar.

No usamos el SDK oficial (google-generativeai) para no agregar una
dependencia nueva: con urllib (stdlib) alcanza para un cliente REST
simple.

Soporta múltiples GEMINI_API_KEY (ver app/ai/key_manager.py): si la key
en uso agota su cuota, se reintenta automáticamente con la siguiente.
"""
from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.ai.key_manager import (
    AllKeysExhaustedError,
    NoApiKeysAvailableError,
    key_manager,
)

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

class MissingApiKeyError(RuntimeError):
    pass

class LLMAPIError(RuntimeError):
    pass

class GeminiAPIError(LLMAPIError):
    pass

def has_ai_configured() -> bool:
    from app.config import settings
    return bool(settings.groq_api_key)


def _do_request(api_key: str, payload: dict, use_model: str) -> dict:
    request = Request(
        f"{GROQ_BASE_URL}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "or-tutor-backend/1.0 (+https://github.com/)",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
            usage = result.get("usage", {})
            if usage:
                print(f"📊 [Groq API] Tokens consumidos - Prompt: {usage.get('prompt_tokens', 0)} | Respuesta: {usage.get('completion_tokens', 0)} | TOTAL: {usage.get('total_tokens', 0)}")
            return result
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise LLMAPIError(f"Groq devolvió HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise LLMAPIError(f"No se pudo contactar a Groq: {exc}") from exc
    except (json.JSONDecodeError, TimeoutError, OSError) as exc:
        raise LLMAPIError(f"Respuesta inesperada de Groq: {exc}") from exc


def generate_content(
    *,
    messages: list[dict],
    tools: list[dict] | None = None,
    tool_choice: dict | str | None = None,
    model: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 2000,
) -> dict:
    from app.config import settings

    use_model = model or settings.groq_model
    api_key = settings.groq_api_key
    if not api_key:
        raise MissingApiKeyError("GROQ_API_KEY no configurada. Obtenla en console.groq.com")

    payload: dict = {
        "model": use_model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if tools:
        # OpenAI/Groq espera un array de objetos con "type": "function"
        payload["tools"] = [{"type": "function", "function": t} for t in tools]
    if tool_choice:
        payload["tool_choice"] = tool_choice

    return _do_request(api_key, payload, use_model)


def get_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Convierte una lista de textos en una lista de vectores numéricos usando
    el modelo gemini-embedding-2.
    """
    from app.config import settings

    if not texts:
        return []

    requests = [
        {
            "model": "models/gemini-embedding-2",
            "content": {"parts": [{"text": text}]}
        }
        for text in texts
    ]

    payload = {"requests": requests}

    try:
        # Llamamos a batchEmbedContents
        response = key_manager.call_with_rotation(
            lambda api_key: _do_batch_embed(api_key, payload)
        )
        return [
            emb["values"] for emb in response.get("embeddings", [])
        ]
    except NoApiKeysAvailableError as exc:
        raise MissingApiKeyError(str(exc)) from exc
    except AllKeysExhaustedError as exc:
        raise MissingApiKeyError(str(exc)) from exc

def _do_batch_embed(api_key: str, payload: dict) -> dict:
    request = Request(
        f"{GEMINI_BASE_URL}/models/gemini-embedding-2:batchEmbedContents",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
            "User-Agent": "or-tutor-backend/1.0 (+https://github.com/)",
        },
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
