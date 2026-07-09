"""
Paso 1 del flujo: enunciado en texto -> Gemini decide qué tipo de
problema es Y extrae las variables, en una sola llamada, usando
function calling FORZADO (tool_config.function_calling_config.mode =
"ANY", restringido a las 6 functions de app/ai/tools.py). Esto
garantiza que la respuesta sea siempre un modelo estructurado listo
para pasarle al solver de Python correspondiente — igual que antes,
solo que ahora el motor detrás es Gemini en vez de Claude.

Este módulo NO tiene fallback con datos de prueba/heurísticos: si no
hay GEMINI_API_KEY configurada, se lanza un error explícito. Todos
los parámetros numéricos que llegan al solver salen de la lectura real
que Gemini hace del enunciado que el usuario envía.
"""
from __future__ import annotations

import json
from app.ai.client import generate_content
from app.ai.tools import CLASSIFICATION_TOOLS, TOOL_NAME_TO_MODULE

SYSTEM_PROMPT = """Eres el motor de clasificación de OR Tutor, un tutor de Investigación \
Operativa. Tu única tarea es leer el enunciado de un ejercicio (en español) y llamar a la \
tool correcta (submit_lp_model, submit_transport_model, submit_network_model, \
submit_ilp_model, submit_dp_model o submit_inventory_model) extrayendo TODOS los \
parámetros numéricos y estructurales necesarios para resolverlo matemáticamente.

Reglas importantes:
- Extrae SIEMPRE los números y datos EXACTOS que aparecen en el enunciado. Nunca \
inventes ni sustituyas cifras por valores "típicos de libro" si el enunciado ya las da.
- Si el problema involucra variables enteras/binarias (unidades no fraccionables \
relevantes, decisiones sí/no, selección de proyectos) usa submit_ilp_model, NO submit_lp_model.
- Si es transporte pero está desbalanceado, extrae los datos tal cual (oferta/demanda \
reales); el balanceo con origen/destino ficticio lo hace el backend automáticamente.
- Solo si el enunciado realmente NO da un dato numérico indispensable para armar el \
modelo (por ejemplo, falta el costo de una restricción), puedes usar un supuesto \
razonable, pero DEBES explicarlo explícitamente en un mensaje de texto ANTES de \
llamar a la tool, dejando claro qué asumiste y por qué. Si el enunciado sí trae el \
dato, ese es el que usas, siempre.
- Usa nombres de variables cortos y consistentes (x1, x2, ... o similares) y coloca \
las descripciones legibles en var_labels, tomadas del enunciado.
- Los nombres de orígenes/destinos/nodos/etapas deben reflejar los del enunciado \
cuando estén disponibles (por ejemplo "Fábrica 1" en vez de "O1"), si el enunciado \
los nombra explícitamente.
"""

def classify_and_extract(statement: str) -> dict:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Enunciado del ejercicio:\n\n{statement}"}
    ]

    response = generate_content(
        messages=messages,
        tools=CLASSIFICATION_TOOLS,
        tool_choice="required",
        max_tokens=2000,
    )

    choices = response.get("choices") or []
    if not choices:
        raise RuntimeError("La IA no devolvió ninguna respuesta. Intenta reformular el enunciado.")

    message = choices[0].get("message", {})
    tool_calls = message.get("tool_calls", [])
    
    # Groq podría devolver un razonamiento previo en content
    text_content = message.get("content", "")

    if not tool_calls:
        raise RuntimeError("La IA no devolvió una clasificación estructurada. Intenta reformular el enunciado.")

    function_call = tool_calls[0].get("function", {})
    tool_name = function_call.get("name")
    
    if tool_name not in TOOL_NAME_TO_MODULE:
        raise RuntimeError(f"La IA llamó a una función desconocida: {tool_name}")

    module_type = TOOL_NAME_TO_MODULE[tool_name]
    
    try:
        params = json.loads(function_call.get("arguments", "{}"))
    except json.DecodeError:
        params = {}

    return {
        "module_type": module_type,
        "params": params,
        "assumptions_note": text_content if text_content and text_content.strip() else None,
    }
