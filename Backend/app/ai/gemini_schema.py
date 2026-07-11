"""
Traductor de los schemas genéricos de app/ai/tools.py (estilo OpenAI/JSON
Schema, con "type" en minúscula) al dialecto exacto que espera la API de
Gemini para function calling (FunctionDeclaration.parameters), donde los
tipos van en MAYÚSCULA ("OBJECT", "STRING", "NUMBER", "INTEGER", "ARRAY",
"BOOLEAN") y no existe "additionalProperties".

Esto se usa en app/ai/client.py (generate_content_gemini) para poder
ofrecerle a Gemini EXACTAMENTE las mismas 6 tools que ya usa Groq
(CLASSIFICATION_TOOLS), garantizando que ambos motores compiten sobre el
mismo contrato de salida y sus resultados sean comparables campo a campo.

NOTA IMPORTANTE (fix de campos vacíos): los objetos con
"additionalProperties" (mapas de clave libre, ej. objective.coefficients,
var_labels, var_types) no tienen equivalente 1:1 en el Schema de Gemini:
ahí no existe "additionalProperties", así que se traducen a un OBJECT sin
"properties" fijas. Sin más contexto, Gemini a veces interpreta ese OBJECT
vacío como "no hace falta llenarlo" y devuelve {}. Para evitarlo, cuando
detectamos este caso le inyectamos una descripción explícita reforzando
que DEBE llenarse con una entrada por variable/clave relevante y que no
puede quedar vacío.
"""
from __future__ import annotations

_TYPE_MAP = {
    "object": "OBJECT",
    "string": "STRING",
    "number": "NUMBER",
    "integer": "INTEGER",
    "boolean": "BOOLEAN",
    "array": "ARRAY",
}

_FREEFORM_MAP_HINT = (
    " [Mapa de forma libre clave->valor: DEBE tener una entrada por cada "
    "variable/clave relevante del enunciado (ej. {\"x1\": 3, \"x2\": 5}). "
    "Nunca lo dejes vacío ({}) si el enunciado permite calcular estos valores.]"
)


def _translate_schema(schema: dict) -> dict:
    """Traduce recursivamente un nodo de JSON Schema genérico al Schema
    de Gemini. Los objetos con "additionalProperties" (mapas de clave
    libre, ej. coeficientes de restricciones) se traducen a un OBJECT sin
    "properties" fijas: Gemini acepta esto como objeto de forma libre,
    que es lo que necesitamos para diccionarios variable -> número.

    Como Gemini no valida additionalProperties, reforzamos con una pista
    en la descripción para que el modelo sepa que igual debe llenarlo."""
    schema_type = schema.get("type")
    node: dict = {}

    if schema_type in _TYPE_MAP:
        node["type"] = _TYPE_MAP[schema_type]

    description = schema.get("description", "")

    if "enum" in schema:
        node["enum"] = schema["enum"]

    if schema_type == "object":
        properties = schema.get("properties")
        if properties:
            node["properties"] = {
                key: _translate_schema(value) for key, value in properties.items()
            }
            if "required" in schema:
                node["required"] = schema["required"]
        elif "additionalProperties" in schema:
            description = (description or "") + _FREEFORM_MAP_HINT
    elif schema_type == "array":
        items = schema.get("items")
        if items:
            node["items"] = _translate_schema(items)

    if description:
        node["description"] = description

    return node


def to_gemini_tools(tools: list[dict]) -> list[dict]:
    """Convierte la lista CLASSIFICATION_TOOLS (formato genérico) en el
    array `functionDeclarations` que espera el campo `tools` de la API
    generateContent de Gemini."""
    declarations = []
    for tool in tools:
        declarations.append(
            {
                "name": tool["name"],
                "description": tool.get("description", ""),
                "parameters": _translate_schema(tool["parameters"]),
            }
        )
    return [{"functionDeclarations": declarations}]