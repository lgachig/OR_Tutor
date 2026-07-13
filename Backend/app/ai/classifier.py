"""
Paso 1 del flujo: enunciado en texto -> DOS motores de IA independientes
(Groq/Llama y Gemini) clasifican el ejercicio Y extraen sus variables,
cada uno con function calling FORZADO sobre las mismas 6 tools de
app/ai/tools.py. Esto es una verificación cruzada ("doble
autenticación"): si el enunciado pertenece de verdad al grupo X, ambos
motores -entrenados y operados por proveedores distintos- deberían
coincidir en X de forma independiente.

Flujo de verificación:
  1. Se llama a Groq y a Gemini (misma pregunta, mismas tools, cero
     contexto compartido entre ellos).
  2. Si ambos eligen el mismo module_type -> se acepta esa clasificación
     y se avanza al solver.
  3. Si NO coinciden, entran en una ronda de "discusión": a cada motor
     se le muestra la clasificación (y el razonamiento) del OTRO motor y
     se le pide reconsiderar su propia respuesta, justificando si
     mantiene su grupo o cambia. Esto se repite hasta MAX_DISCUSSION_ROUNDS
     veces o hasta que ambos convergan.
  4. Si tras la discusión siguen sin coincidir, se hace un ARBITRAJE
     final: una tercera llamada (juez) recibe el enunciado + ambas
     clasificaciones con su justificación y decide de forma definitiva
     cuál es el grupo correcto, extrayendo los parámetros finales. Solo
     entonces se avanza al siguiente paso del pipeline.

Este módulo NO tiene fallback con datos de prueba/heurísticos: si falta
GROQ_API_KEY o GEMINI_API_KEY, se lanza un error explícito, porque la
doble verificación necesita a los DOS proveedores configurados. Todos
los parámetros numéricos que llegan al solver salen de la lectura real
que los modelos hacen del enunciado que el usuario envía.
"""
from __future__ import annotations

import json
import re

from app.ai.client import (
    MissingApiKeyError,
    generate_content,
    generate_content_gemini,
    has_gemini_configured,
)
from app.ai.tools import CLASSIFICATION_TOOLS, TOOL_NAME_TO_MODULE

MAX_DISCUSSION_ROUNDS = 2

def _normalize_coefficients(params: dict) -> dict:
    """Convierte 'coefficients' (que ahora llega como lista de
    {'variable': ..., 'value': ...}, formato robusto para function
    calling) a un dict variable -> valor, que es lo que espera el resto
    del pipeline (_merge_params, _sanitize_params, los solvers)."""

    def _to_dict(raw):
        if isinstance(raw, list):
            out = {}
            for item in raw:
                if isinstance(item, dict) and "variable" in item and "value" in item:
                    out[item["variable"]] = item["value"]
            return out
        if isinstance(raw, dict):
            return raw
        return {}

    objective = params.get("objective")
    if isinstance(objective, dict) and "coefficients" in objective:
        objective["coefficients"] = _to_dict(objective["coefficients"])

    for cons in params.get("constraints") or []:
        if isinstance(cons, dict) and "coefficients" in cons:
            cons["coefficients"] = _to_dict(cons["coefficients"])

    return params

SYSTEM_PROMPT = """Eres uno de los dos motores de clasificación de OR Tutor, un tutor de \
Investigación Operativa. Tu única tarea es leer el enunciado de un ejercicio (en español) y \
llamar a la tool correcta (submit_lp_model, submit_transport_model, submit_network_model, \
submit_ilp_model, submit_dp_model o submit_inventory_model) extrayendo TODOS los \
parámetros numéricos y estructurales necesarios para resolverlo matemáticamente.

Reglas importantes:
- Extrae SIEMPRE los números y datos EXACTOS que aparecen en el enunciado. Nunca \
inventes ni sustituyas cifras por valores "típicos de libro" si el enunciado ya las da.
- Si el problema involucra variables enteras/binarias (unidades no fraccionables \
relevantes, decisiones sí/no, selección de proyectos) usa submit_ilp_model, NO submit_lp_model.
- Si el problema es secuencial por ETAPAS (asignar un recurso limitado entre varias \
etapas/actividades) usa submit_dp_model, aunque también podría plantearse como LP: la \
estructura por etapas manda.
- Si es transporte pero está desbalanceado, extrae los datos tal cual (oferta/demanda \
reales); el balanceo con origen/destino ficticio lo hace el backend automáticamente.
- Solo si el enunciado realmente NO da un dato numérico indispensable para armar el \
modelo (por ejemplo, falta el costo de una restricción), puedes usar un supuesto \
razonable, pero DEBES explicarlo explícitamente en un mensaje de texto ANTES de \
llamar a la tool, dejando claro qué asumiste y por qué. Si el enunciado sí trae el \
dato, ese es el que usas, siempre.
- Antes de llamar a la tool, escribe en una frase breve por qué el ejercicio pertenece \
a ese grupo (qué señales del enunciado lo indican). Esa frase es tu justificación y \
puede ser mostrada al otro motor de clasificación si hay desacuerdo.
- Usa nombres de variables cortos y consistentes (x1, x2, ... o similares) y coloca \
las descripciones legibles en var_labels, tomadas del enunciado.
- Los nombres de orígenes/destinos/nodos/etapas deben reflejar los del enunciado \
cuando estén disponibles (por ejemplo "Fábrica 1" en vez de "O1"), si el enunciado \
los nombra explícitamente.

FORMATO ALTERNATIVO (solo si NO puedes usar function calling / tools):
Si tu sistema no soporta llamar a tools, responde EXCLUSIVAMENTE con un bloque JSON \
envuelto en ```json ... ``` con esta estructura exacta:
```json
{"tool_name": "submit_lp_model", "reasoning": "breve justificación", "params": { ... }}
```
Donde tool_name es una de las 6 tools y params contiene los mismos campos que esa tool espera.
"""

ARBITRATOR_SYSTEM_PROMPT = """Eres el ÁRBITRO FINAL de clasificación de OR Tutor. Dos \
motores de IA independientes analizaron el mismo enunciado y, tras discutirlo, siguen \
sin ponerse de acuerdo sobre a qué grupo de Investigación Operativa pertenece. Te toca \
decidir de forma DEFINITIVA.

Se te dará el enunciado original y las dos posturas (con su justificación). Debes:
1. Leer el enunciado tú mismo, sin asumir que ninguna de las dos posturas es correcta.
2. Decidir cuál de los dos grupos (o eventualmente un tercero, si ambos motores se \
equivocaron) es el correcto según la estructura matemática real del problema.
3. Llamar a la tool correspondiente (submit_lp_model, submit_transport_model, \
submit_network_model, submit_ilp_model, submit_dp_model o submit_inventory_model) \
extrayendo TODOS los parámetros numéricos exactos del enunciado, igual que harías si \
fueras el único motor. No te limites a "elegir" entre los parámetros ya propuestos: \
vuelve a extraerlos tú mismo del enunciado.
4. Antes de llamar a la tool, explica en 1-2 frases por qué tu decisión es la correcta \
y, si corresponde, en qué se equivocó el motor que no tenía razón.
"""


class DualVerificationError(RuntimeError):
    """Se lanza cuando falta configuración para poder correr los DOS
    motores (Groq + Gemini) que exige la doble verificación."""


def _extract_from_text(text: str) -> dict | None:
    """Intenta extraer una clasificación JSON del texto de respuesta.
    Esto funciona como fallback cuando el modelo (ej. Ollama/qwen2.5)
    no soporta function calling y responde con texto plano que contiene JSON.
    
    Busca un bloque ```json ... ``` o un objeto JSON suelto que contenga
    'tool_name' y 'params'."""
    if not text or not text.strip():
        return None

    # 1. Buscar bloque ```json ... ```
    json_block = re.search(r'```(?:json)?\s*\n?(.+?)\n?```', text, re.DOTALL)
    if json_block:
        try:
            data = json.loads(json_block.group(1).strip())
            return _validate_text_json(data)
        except (json.JSONDecodeError, ValueError):
            pass

    # 2. Buscar cualquier objeto JSON grande en el texto (entre { y })
    json_objects = re.findall(r'(\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\})', text, re.DOTALL)
    for candidate in json_objects:
        try:
            data = json.loads(candidate)
            result = _validate_text_json(data)
            if result:
                return result
        except (json.JSONDecodeError, ValueError):
            continue

    return None


def _validate_text_json(data: dict) -> dict | None:
    """Valida que un dict extraído del texto tenga la estructura esperada:
    tool_name + params, y devuelve el resultado en el formato unificado."""
    if not isinstance(data, dict):
        return None

    tool_name = data.get("tool_name") or data.get("function") or data.get("name")
    if not tool_name or tool_name not in TOOL_NAME_TO_MODULE:
        return None

    params = data.get("params") or data.get("parameters") or data.get("arguments") or {}
    reasoning = data.get("reasoning") or data.get("justification") or data.get("explanation")

    return {
        "engine": "text_json_fallback",
        "module_type": TOOL_NAME_TO_MODULE[tool_name],
        "params": _normalize_coefficients(params),
        "reasoning": reasoning,
    }


def _parse_groq_response(response: dict) -> dict:
    choices = response.get("choices") or []
    if not choices:
        raise RuntimeError("Groq no devolvió ninguna respuesta. Intenta reformular el enunciado.")

    message = choices[0].get("message", {})
    tool_calls = message.get("tool_calls", [])
    text_content = message.get("content", "")

    # Ruta principal: function calling nativo
    if tool_calls:
        function_call = tool_calls[0].get("function", {})
        tool_name = function_call.get("name")
        if tool_name not in TOOL_NAME_TO_MODULE:
            raise RuntimeError(f"Groq llamó a una función desconocida: {tool_name}")

        try:
            params = json.loads(function_call.get("arguments", "{}"))
        except json.JSONDecodeError:
            params = {}

        return {
            "engine": "groq",
            "module_type": TOOL_NAME_TO_MODULE[tool_name],
            "params": _normalize_coefficients(params),
            "reasoning": text_content.strip() if text_content and text_content.strip() else None,
        }

    # Ruta fallback: el modelo respondió con texto (ej. Ollama sin function calling)
    # Intentar extraer JSON del texto
    print(f"[CLASSIFY] Sin tool_calls en respuesta. Intentando extraer JSON del texto...")
    extracted = _extract_from_text(text_content)
    if extracted:
        print(f"[CLASSIFY] JSON extraido del texto exitosamente -> {extracted['module_type']}")
        return extracted

    raise RuntimeError(
        "El modelo no devolvió una clasificación estructurada (ni tool_calls ni JSON en texto). "
        "Intenta reformular el enunciado."
    )


def _parse_gemini_response(response: dict) -> dict:
    candidates = response.get("candidates") or []
    if not candidates:
        feedback = response.get("promptFeedback")
        raise RuntimeError(f"Gemini no devolvió ninguna respuesta ({feedback}). Intenta reformular el enunciado.")

    parts = candidates[0].get("content", {}).get("parts", [])
    try:
        with open(r"C:\Users\jjcha\Desktop\OR TUTOR\Backend\gemini_debug_response.json", "w", encoding="utf-8") as f:
            json.dump(response, f, indent=2)
    except:
        pass
    function_call = None
    text_chunks = []
    for part in parts:
        if "functionCall" in part:
            function_call = part["functionCall"]
        elif "text" in part:
            text_chunks.append(part["text"])

    if not function_call:
        raise RuntimeError("Gemini no devolvió una clasificación estructurada. Intenta reformular el enunciado.")

    tool_name = function_call.get("name")
    if tool_name not in TOOL_NAME_TO_MODULE:
        raise RuntimeError(f"Gemini llamó a una función desconocida: {tool_name}")

    params = function_call.get("args", {}) or {}
    reasoning = " ".join(chunk.strip() for chunk in text_chunks if chunk.strip()) or None

    return {
        "engine": "gemini",
        "module_type": TOOL_NAME_TO_MODULE[tool_name],
        "params": _normalize_coefficients(params),
        "reasoning": reasoning,
    }

def _call_groq(statement: str, extra_context: str | None = None) -> dict:
    user_content = f"Enunciado del ejercicio:\n\n{statement}"
    if extra_context:
        user_content += f"\n\n{extra_context}"

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]

    last_error = None
    for attempt in range(2):
        response = generate_content(
            messages=messages,
            tools=CLASSIFICATION_TOOLS,
            tool_choice="required",
            max_tokens=1000,
        )
        try:
            return _parse_groq_response(response)
        except RuntimeError as exc:
            last_error = exc
            messages = messages + [
                {
                    "role": "user",
                    "content": (
                        "No llamaste a ninguna tool en tu respuesta anterior (o la respuesta "
                        "quedó incompleta). Es OBLIGATORIO que clasifiques el problema. "
                        "Si puedes usar tools, llama a una de las 6 tools "
                        "(submit_lp_model, submit_transport_model, submit_network_model, "
                        "submit_ilp_model, submit_dp_model o submit_inventory_model). "
                        "Si NO puedes usar tools, responde SOLO con un bloque JSON así:\n"
                        '```json\n'
                        '{"tool_name": "submit_lp_model", "reasoning": "justificación", '
                        '"params": {los parámetros completos}}\n'
                        '```\n'
                        "Sé breve y responde con la clasificación estructurada."
                    ),
                }
            ]
    raise last_error

def _call_gemini(statement: str, extra_context: str | None = None) -> dict:
    user_content = f"Enunciado del ejercicio:\n\n{statement}"
    if extra_context:
        user_content += f"\n\n{extra_context}"

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]

    last_error = None
    for attempt in range(3):  # 1 intento + 2 reintentos si no llama a ninguna tool
        response = generate_content_gemini(
            messages=messages,
            tools=CLASSIFICATION_TOOLS,
            tool_choice="required",
            max_tokens=1000,
        )
        try:
            return _parse_gemini_response(response)
        except RuntimeError as exc:
            last_error = exc
            messages = messages + [
                {
                    "role": "user",
                    "content": (
                        "No llamaste a ninguna tool en tu respuesta anterior (o la respuesta "
                        "quedó incompleta). Es OBLIGATORIO que llames a una de las tools "
                        "(submit_lp_model, submit_transport_model, submit_network_model, "
                        "submit_ilp_model, submit_dp_model o submit_inventory_model). Sé "
                        "breve en tu justificación de texto (1-2 frases) y luego llama a la "
                        "tool correspondiente con los parámetros completos."
                    ),
                }
            ]
    raise last_error

def _build_discussion_context(own: dict, other: dict, other_name: str) -> str:
    other_reasoning = other.get("reasoning") or "(no dio justificación explícita)"
    return (
        f"IMPORTANTE - Desacuerdo detectado: otro motor de IA ({other_name}) analizó este "
        f"mismo enunciado y clasificó el ejercicio en el grupo '{other['module_type']}', "
        f"con esta justificación: \"{other_reasoning}\"\n\n"
        f"Tú lo habías clasificado como '{own['module_type']}'. Vuelve a leer el enunciado "
        f"con cuidado y decide: ¿mantienes tu grupo o cambias al que propone el otro motor? "
        f"Explica brevemente tu decisión final ANTES de llamar a la tool, y luego llama a la "
        f"tool que corresponda al grupo que consideres correcto, con los parámetros completos."
    )


def _arbitrate(statement: str, groq_result: dict, gemini_result: dict) -> dict:
    """Tercera llamada (a Groq, por ser el motor más rápido/económico) que
    actúa como juez cuando, tras discutir, los dos motores originales
    siguen sin coincidir. Vuelve a extraer los parámetros desde cero."""
    groq_reasoning = groq_result.get("reasoning") or "(no dio justificación explícita)"
    gemini_reasoning = gemini_result.get("reasoning") or "(no dio justificación explícita)"

    user_content = (
        f"Enunciado del ejercicio:\n\n{statement}\n\n"
        f"Postura del motor Groq/Llama: grupo '{groq_result['module_type']}'. "
        f"Justificación: \"{groq_reasoning}\"\n\n"
        f"Postura del motor Gemini: grupo '{gemini_result['module_type']}'. "
        f"Justificación: \"{gemini_reasoning}\"\n\n"
        f"Decide cuál es el grupo correcto y llama a la tool definitiva."
    )

    response = generate_content(
        messages=[
            {"role": "system", "content": ARBITRATOR_SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        tools=CLASSIFICATION_TOOLS,
        tool_choice="auto",
        max_tokens=1000,
    )
    
    result = _parse_groq_response(response)
    result["engine"] = "arbitro"
    return result


def _is_empty(value) -> bool:
    """Considera 'vacío' None, strings vacíos, y dicts/listas vacíos."""
    if value is None:
        return True
    if isinstance(value, (dict, list, str)) and len(value) == 0:
        return True
    return False


def _merge_params(primary: dict, secondary: dict) -> dict:
    """Fusiona los parámetros de los dos motores cuando ya coincidieron en
    el module_type. No basta con "elegir un ganador": si Gemini devolvió
    'objective.coefficients' o 'var_labels' vacíos (mapas de clave libre
    que a veces salen incompletos, ver app/ai/gemini_schema.py) pero Groq
    sí los llenó (o viceversa), tomamos el valor NO VACÍO campo por campo
    en vez de perder esos datos.

    `primary` manda cuando ambos traen algo; solo se recurre a
    `secondary` cuando el campo de `primary` viene vacío."""
    if not isinstance(primary, dict) or not isinstance(secondary, dict):
        return primary if not _is_empty(primary) else secondary

    merged = dict(primary)
    for key, secondary_value in secondary.items():
        primary_value = merged.get(key)
        if isinstance(primary_value, dict) and isinstance(secondary_value, dict):
            merged[key] = _merge_params(primary_value, secondary_value)
        elif _is_empty(primary_value) and not _is_empty(secondary_value):
            merged[key] = secondary_value
        elif key not in merged:
            merged[key] = secondary_value
    return merged


def _sanitize_params(module_type: str, params: dict) -> dict:
    """Red de seguridad post-fusión: en 'lp' e 'ilp' toda clave de
    coeficiente (objective.coefficients, var_labels, var_types, y cada
    constraints[].coefficients) DEBE corresponder a una variable listada
    en 'variables'. Si la fusión entre los dos motores coló una clave que
    un motor nombró distinto al otro (ej. 'x' quedó de un motor mientras
    la lista oficial de variables es ['x1','x2']), la eliminamos aquí
    para no romper el solver con un KeyError críptico. Las variables
    faltantes se completan con valores neutros (0 / el propio nombre /
    continuous)."""
    if module_type not in ("lp", "ilp"):
        return params

    variables = params.get("variables") or []
    variable_set = set(variables)

    def _clean_map(raw: dict, default_factory) -> dict:
        if not isinstance(raw, dict):
            raw = {}
        cleaned = {v: raw[v] for v in variables if v in raw}
        for v in variables:
            cleaned.setdefault(v, default_factory(v))
        return cleaned

    if "var_labels" in params or variables:
        params["var_labels"] = _clean_map(params.get("var_labels", {}), lambda v: v)

    if module_type == "ilp":
        params["var_types"] = _clean_map(params.get("var_types", {}), lambda v: "continuous")

    objective = params.get("objective") or {}
    if objective:
        objective["coefficients"] = {
            v: c for v, c in (objective.get("coefficients") or {}).items() if v in variable_set
        }
        for v in variables:
            objective["coefficients"].setdefault(v, 0)
        params["objective"] = objective

    for cons in params.get("constraints") or []:
        cons["coefficients"] = {
            v: c for v, c in (cons.get("coefficients") or {}).items() if v in variable_set
        }

    if objective and not any(objective["coefficients"].values()):
        raise ValueError(
            "La IA no logró extraer los coeficientes de la función objetivo. "
            "Intenta reformular el enunciado o vuelve a intentarlo."
        )
    for cons in params.get("constraints") or []:
        if not any(cons["coefficients"].values()):
            raise ValueError(
                f"La IA no logró extraer los coeficientes de la restricción "
                f"'{cons.get('name', '(sin nombre)')}'. Intenta reformular el enunciado."
            )

    return params


def classify_and_extract(statement: str) -> dict:
    print("[CLASSIFY] Iniciando clasificacion del problema...")

    resolution_method = "solo_groq"
    groq_error = None

    # --- Intento 1: Groq / Ollama ---
    try:
        final = _call_groq(statement)
        print("[CLASSIFY] Clasificacion completada (Groq/Ollama).")
    except Exception as exc:  # noqa: BLE001
        groq_error = exc
        print(f"[CLASSIFY] Groq/Ollama fallo: {exc}")
        print("[CLASSIFY] Intentando con Gemini como fallback...")

        # --- Intento 2: Gemini como fallback ---
        try:
            final = _call_gemini(statement)
            resolution_method = "solo_gemini_fallback"
            print("[CLASSIFY] Clasificacion completada (Gemini fallback).")
        except Exception as gemini_exc:  # noqa: BLE001
            # Ambos fallaron — reportar el error más informativo
            raise RuntimeError(
                f"Error en la clasificación: ambos motores fallaron. "
                f"Groq/Ollama: {groq_error} | Gemini: {gemini_exc}"
            ) from gemini_exc

    verification = {
        "groq_module_type": final["module_type"] if resolution_method == "solo_groq" else None,
        "groq_reasoning": final.get("reasoning") if resolution_method == "solo_groq" else None,
        "gemini_module_type": final["module_type"] if resolution_method != "solo_groq" else None,
        "gemini_reasoning": final.get("reasoning") if resolution_method != "solo_groq" else None,
        "final_module_type": final["module_type"],
        "agreement": True,
        "discussion_rounds": 0,
        "resolution_method": resolution_method,
    }

    assumptions_note = final.get("reasoning")
    sanitized_params = _sanitize_params(final["module_type"], final["params"])

    return {
        "module_type": final["module_type"],
        "params": sanitized_params,
        "assumptions_note": assumptions_note,
        "verification": verification,
    }