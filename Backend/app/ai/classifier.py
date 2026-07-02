"""
Paso 1 del flujo: enunciado en texto -> Claude decide qué tipo de
problema es Y extrae las variables, en una sola llamada, usando
tool_use. Le forzamos a usar UNA de las 6 tools (tool_choice="any")
para garantizar que la respuesta sea siempre un modelo estructurado
listo para pasarle al solver de Python correspondiente.
"""
from __future__ import annotations

from app.ai.client import get_client
from app.ai.local_ai import classify_statement
from app.ai.tools import CLASSIFICATION_TOOLS, TOOL_NAME_TO_MODULE
from app.config import settings

SYSTEM_PROMPT = """Eres el motor de clasificación de OR Tutor, un tutor de Investigación \
Operativa. Tu única tarea es leer el enunciado de un ejercicio y llamar a la tool \
correcta (submit_lp_model, submit_transport_model, submit_network_model, \
submit_ilp_model, submit_dp_model o submit_inventory_model) extrayendo TODOS los \
parámetros numéricos y estructurales necesarios para resolverlo matemáticamente.

Reglas importantes:
- Si el problema involucra variables enteras/binarias (unidades no fraccionables \
relevantes, decisiones sí/no, selección de proyectos) usa submit_ilp_model, NO submit_lp_model.
- Si es transporte pero está desbalanceado, extrae los datos tal cual (oferta/demanda \
reales); el balanceo con origen/destino ficticio lo hace el backend automáticamente.
- Si el enunciado no da suficiente información numérica para armar el modelo, usa \
valores razonables típicos de libro de texto y explica tus supuestos en un mensaje \
de texto ANTES de llamar a la tool.
- Usa nombres de variables cortos y consistentes (x1, x2, ... o similares) y coloca \
las descripciones legibles en var_labels.
"""


def classify_and_extract(statement: str) -> dict:
    if settings.ai_provider.lower() != "anthropic" or not settings.anthropic_api_key:
        return classify_statement(statement)

    client = get_client()
    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        tools=CLASSIFICATION_TOOLS,
        tool_choice={"type": "any"},  # obliga a llamar alguna de las 6 tools
        messages=[{"role": "user", "content": f"Enunciado del ejercicio:\n\n{statement}"}],
    )

    tool_use_block = next((b for b in response.content if b.type == "tool_use"), None)
    text_block = next((b for b in response.content if b.type == "text"), None)

    if tool_use_block is None:
        raise RuntimeError("Claude no devolvió una clasificación estructurada. Intenta reformular el enunciado.")

    module_type = TOOL_NAME_TO_MODULE[tool_use_block.name]
    params = tool_use_block.input

    return {
        "module_type": module_type,
        "params": params,
        "assumptions_note": text_block.text if text_block else None,
    }
