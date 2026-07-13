"""
Wrapper delgado sobre dos proveedores de IA:

  - Groq (`generate_content`): API compatible con OpenAI (chat.completions),
    usada como motor A de clasificación/chat/tutor.
  - Gemini (`generate_content_gemini`): API REST nativa `generateContent`,
    usada como motor B de clasificación (doble verificación, ver
    app/ai/classifier.py) y para embeddings (`get_embeddings`).

Todo el resto de app/ai/ (classifier.py, analysis.py, tutor.py) pasa por
aquí para hacer la llamada HTTP real, así la lógica de armar el payload y
leer errores vive en un solo lugar.

No usamos SDKs oficiales para no agregar dependencias nuevas: con urllib
(stdlib) alcanza para clientes REST simples.

Gemini soporta múltiples GEMINI_API_KEY (ver app/ai/key_manager.py): si
la key en uso agota su cuota, se reintenta automáticamente con la
siguiente.
"""
from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.ai.gemini_schema import to_gemini_tools
from app.ai.key_manager import (
    AllKeysExhaustedError,
    NoApiKeysAvailableError,
    key_manager,
    groq_key_manager,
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
    return settings.use_ollama or bool(settings.groq_api_key)


def has_gemini_configured() -> bool:
    from app.config import settings
    return bool(settings.resolved_api_keys())


def has_dual_verification_configured() -> bool:
    from app.config import settings
    if settings.use_ollama:
        return True
    return has_ai_configured() and has_gemini_configured()


def _do_request(api_key: str, payload: dict, use_model: str, base_url: str = GROQ_BASE_URL) -> dict:
    request = Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "or-tutor-backend/1.0 (+https://github.com/)",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=300) as response:
            result = json.loads(response.read().decode("utf-8"))
            usage = result.get("usage", {})
            if usage:
                print(f"[API] Tokens consumidos - Prompt: {usage.get('prompt_tokens', 0)} | Respuesta: {usage.get('completion_tokens', 0)} | TOTAL: {usage.get('total_tokens', 0)}")
            return result
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise LLMAPIError(f"La API devolvió HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise LLMAPIError(f"No se pudo contactar a la API: {exc}") from exc
    except (json.JSONDecodeError, TimeoutError, OSError) as exc:
        raise LLMAPIError(f"Respuesta inesperada de la API: {exc}") from exc


def _generate_content_gemini_openai_adapter(
    *,
    messages: list[dict],
    tools: list[dict] | None = None,
    tool_choice: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 2000,
) -> dict:
    response = generate_content_gemini(
        messages=messages,
        tools=tools,
        tool_choice=tool_choice,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    
    choices = []
    candidates = response.get("candidates", [])
    if candidates:
        first = candidates[0]
        parts = first.get("content", {}).get("parts", [])
        
        text_parts = []
        tool_calls = []
        for i, part in enumerate(parts):
            if "text" in part:
                text_parts.append(part["text"])
            elif "functionCall" in part:
                fc = part["functionCall"]
                tool_calls.append({
                    "id": f"call_{i}",
                    "type": "function",
                    "function": {
                        "name": fc.get("name", ""),
                        "arguments": json.dumps(fc.get("args", {}))
                    }
                })
                
        message = {}
        if text_parts:
            message["content"] = "".join(text_parts)
        if tool_calls:
            message["tool_calls"] = tool_calls
            
        choices.append({"message": message})
        
    return {"choices": choices}


def generate_content(
    *,
    messages: list[dict],
    tools: list[dict] | None = None,
    tool_choice: dict | str | None = None,
    model: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 2000,
) -> dict:
    """Cadena de prioridad inteligente:
      1. Groq (cloud, ~1-2s, gratis) — si GROQ_API_KEY está configurada
      2. Gemini via adapter (cloud, ~2-3s, gratis) — si GEMINI_API_KEYS están configuradas
      3. Ollama (local, ~15-60s, sin internet) — si USE_OLLAMA=True

    Antes todo iba directo a Ollama cuando USE_OLLAMA=True, haciendo que
    TODO fuera lento. Ahora USE_OLLAMA significa "disponible como respaldo
    de emergencia", no "usar para todo".
    """
    from app.config import settings

    # --- Preparar payload genérico ---
    def _build_payload(mdl: str, is_ollama: bool = False) -> dict:
        p: dict = {"model": mdl, "messages": messages, "temperature": temperature}
        if not is_ollama:
            p["max_tokens"] = max_tokens
        if tools:
            p["tools"] = [{"type": "function", "function": t} for t in tools]
        if tool_choice:
            p["tool_choice"] = tool_choice
        return p

    # --- Intento 1: Groq con rotación de keys (cloud, más rápido) ---
    if groq_key_manager.has_keys():
        use_model = model or settings.groq_model
        payload = _build_payload(use_model)
        try:
            return groq_key_manager.call_with_rotation(
                lambda api_key: _do_request(api_key, payload, use_model)
            )
        except Exception as exc:
            print(f"[AI] Groq falló (todas las keys): {exc}. Intentando Gemini...")

    # --- Intento 2: Gemini via adapter (cloud, segundo más rápido) ---
    if has_gemini_configured():
        try:
            return _generate_content_gemini_openai_adapter(
                messages=messages,
                tools=tools,
                tool_choice="auto" if tool_choice else None,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        except Exception as exc:
            print(f"[AI] Gemini falló ({type(exc).__name__}: {exc}). Intentando Ollama local...")

    # --- Intento 3: Ollama (local, lento pero sin dependencia de internet) ---
    if settings.use_ollama:
        use_model = model or settings.ollama_model
        return _do_request("ollama", _build_payload(use_model, is_ollama=True), use_model, base_url=settings.ollama_base_url)

    # --- Sin ningún proveedor disponible ---
    raise MissingApiKeyError(
        "No hay ningún proveedor de IA configurado. Configura GROQ_API_KEY, "
        "GEMINI_API_KEYS, o activa USE_OLLAMA en el archivo .env"
    )


def _messages_to_gemini_payload(messages: list[dict]) -> tuple[dict | None, list[dict]]:
    """Convierte los `messages` en formato OpenAI (role/content/tool_calls) al formato
    que espera generateContent de Gemini, soportando function calling."""
    system_instruction = None
    contents: list[dict] = []
    
    # Mapeo de tool_call_id a nombre de función para poder construir functionResponse sin error 400 en Groq
    tool_call_names: dict[str, str] = {}
    
    for message in messages:
        role = message.get("role")
        content = message.get("content", "") or ""
        
        if role == "system":
            system_instruction = {"parts": [{"text": content}]}
        elif role == "assistant":
            parts = []
            if content:
                parts.append({"text": content})
            if "tool_calls" in message:
                for tc in message["tool_calls"]:
                    fc = tc.get("function", {})
                    tc_id = tc.get("id")
                    if tc_id:
                        tool_call_names[tc_id] = fc.get("name", "")
                    try:
                        args = json.loads(fc.get("arguments", "{}"))
                    except json.JSONDecodeError:
                        args = {}
                    parts.append({
                        "functionCall": {
                            "name": fc.get("name", ""),
                            "args": args
                        }
                    })
            if not parts:
                parts.append({"text": " "}) # Evitar error de API por parts vacío
            contents.append({"role": "model", "parts": parts})
        elif role == "tool":
            # Formato de respuesta de tool
            try:
                resp_json = json.loads(content)
            except json.JSONDecodeError:
                resp_json = {"result": content}
                
            tc_id = message.get("tool_call_id")
            tool_name = tool_call_names.get(tc_id) if tc_id else message.get("name", "unknown_tool")
                
            contents.append({
                "role": "user",
                "parts": [{
                    "functionResponse": {
                        "name": tool_name,
                        "response": resp_json
                    }
                }]
            })
        else:
            contents.append({"role": "user", "parts": [{"text": content or " "}]})
            
    return system_instruction, contents


def _do_request_gemini(api_key: str, payload: dict, model: str) -> dict:
    request = Request(
        f"{GEMINI_BASE_URL}/models/{model}:generateContent",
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
            result = json.loads(response.read().decode("utf-8"))
            usage = result.get("usageMetadata", {})
            if usage:
                print(
                    f"[Gemini API] Tokens consumidos - Prompt: {usage.get('promptTokenCount', 0)} "
                    f"| Respuesta: {usage.get('candidatesTokenCount', 0)} "
                    f"| TOTAL: {usage.get('totalTokenCount', 0)}"
                )
            return result
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise GeminiAPIError(f"Gemini devolvió HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise GeminiAPIError(f"No se pudo contactar a Gemini: {exc}") from exc
    except (json.JSONDecodeError, TimeoutError, OSError) as exc:
        raise GeminiAPIError(f"Respuesta inesperada de Gemini: {exc}") from exc


def generate_content_gemini(
    *,
    messages: list[dict],
    tools: list[dict] | None = None,
    tool_choice: str | None = None,
    model: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 2000,
) -> dict:
    """Motor B de clasificación (ver app/ai/classifier.py): llama a la API
    nativa `generateContent` de Gemini, usando function calling FORZADO
    (mode "ANY") sobre las mismas tools genéricas de app/ai/tools.py
    (traducidas por app/ai/gemini_schema.py), para que su salida sea
    directamente comparable con la de Groq (generate_content).

    Rota automáticamente entre las GEMINI_API_KEY configuradas si alguna
    agota su cuota (ver app/ai/key_manager.py).
    """
    from app.config import settings

    use_model = model or settings.gemini_model
    system_instruction, contents = _messages_to_gemini_payload(messages)

    payload: dict = {
        "contents": contents,
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_tokens,
        },
    }
    if system_instruction:
        payload["systemInstruction"] = system_instruction
    if tools:
        payload["tools"] = to_gemini_tools(tools)
    if tool_choice == "required" and tools:
        allowed_names = [t["name"] for t in tools]
        payload["toolConfig"] = {
            "functionCallingConfig": {
                "mode": "ANY",
                "allowedFunctionNames": allowed_names,
            }
        }

    try:
        return key_manager.call_with_rotation(
            lambda api_key: _do_request_gemini(api_key, payload, use_model)
        )
    except NoApiKeysAvailableError as exc:
        raise MissingApiKeyError(str(exc)) from exc
    except AllKeysExhaustedError as exc:
        raise MissingApiKeyError(str(exc)) from exc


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

try:
    from chromadb import Documents, EmbeddingFunction, Embeddings
    class GeminiEmbeddingFunction(EmbeddingFunction):
        def __call__(self, input: Documents) -> Embeddings:
            return get_embeddings(list(input))
except ImportError:
    class GeminiEmbeddingFunction:
        pass

