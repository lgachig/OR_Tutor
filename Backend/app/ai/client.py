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


def has_gemini_configured() -> bool:
    from app.config import settings
    return bool(settings.resolved_api_keys())


def has_dual_verification_configured() -> bool:
    """True si hay lo necesario para la doble verificación de clasificación
    (Groq + Gemini). Si falta alguno, classify_and_extract debe fallar con
    un error explícito en vez de degradar silenciosamente a un solo motor."""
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
        with urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
            usage = result.get("usage", {})
            if usage:
                print(f"📊 [API] Tokens consumidos - Prompt: {usage.get('prompt_tokens', 0)} | Respuesta: {usage.get('completion_tokens', 0)} | TOTAL: {usage.get('total_tokens', 0)}")
            return result
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise LLMAPIError(f"El proveedor devolvió HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise LLMAPIError(f"No se pudo contactar al proveedor de IA: {exc}") from exc
    except (json.JSONDecodeError, TimeoutError, OSError) as exc:
        raise LLMAPIError(f"Respuesta inesperada del proveedor: {exc}") from exc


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
    from app.config import settings
    
    if settings.use_local_ollama:
        use_model = model or settings.ollama_model
        api_key = "ollama"
        base_url = "http://localhost:11434/v1"
    else:
        use_model = model or settings.groq_model
        api_key = settings.groq_api_key
        base_url = GROQ_BASE_URL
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

    try:
        return _do_request(api_key, payload, use_model, base_url=base_url)
    except Exception as exc:
        if "429" in str(exc) or "rate_limit" in str(exc).lower() or "limit" in str(exc).lower() or "413" in str(exc):
            print("⚠️ [Fallback] Límite de Groq alcanzado. Usando Gemini de forma transparente.")
            return _generate_content_gemini_openai_adapter(
                messages=messages,
                tools=tools,
                tool_choice="required" if tool_choice else None,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        raise


def _messages_to_gemini_payload(messages: list[dict]) -> tuple[dict | None, list[dict]]:
    """Convierte los `messages` en formato OpenAI (role/content/tool_calls) al formato
    que espera generateContent de Gemini, soportando function calling."""
    system_instruction = None
    contents: list[dict] = []
    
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
                
            contents.append({
                "role": "user",
                "parts": [{
                    "functionResponse": {
                        "name": message.get("name", "unknown_tool"),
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
                    f"📊 [Gemini API] Tokens consumidos - Prompt: {usage.get('promptTokenCount', 0)} "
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

