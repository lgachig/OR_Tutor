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

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"


class MissingApiKeyError(RuntimeError):
    """Se lanza cuando no hay ninguna GEMINI_API_KEY configurada, o cuando
    todas las configuradas agotaron su cuota.

    A propósito NO hacemos fallback silencioso a datos inventados: si
    no hay forma de llamar a la IA real, la app debe decirlo claro en
    vez de resolver con supuestos/heurísticas de relleno.
    """


class GeminiAPIError(RuntimeError):
    """La API de Gemini respondió con un error HTTP (no relacionado a
    cuota) o algo no parseable."""


def has_ai_configured() -> bool:
    return key_manager.has_keys()


def _do_request(api_key: str, payload: dict, use_model: str) -> dict:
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
        # Propagamos el código HTTP en el mensaje para que key_manager pueda
        # detectar 429 (cuota) y decidir si vale la pena rotar de key.
        raise GeminiAPIError(f"Gemini devolvió HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise GeminiAPIError(f"No se pudo contactar a Gemini: {exc}") from exc
    except (json.JSONDecodeError, TimeoutError, OSError) as exc:
        raise GeminiAPIError(f"Respuesta inesperada de Gemini: {exc}") from exc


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
    si no hay ninguna key disponible (o todas agotaron cuota), o
    GeminiAPIError si la API responde con un error no relacionado a cuota.
    """
    from app.config import settings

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

    try:
        return key_manager.call_with_rotation(lambda api_key: _do_request(api_key, payload, use_model))
    except NoApiKeysAvailableError as exc:
        raise MissingApiKeyError(str(exc)) from exc
    except AllKeysExhaustedError as exc:
        raise MissingApiKeyError(str(exc)) from exc
