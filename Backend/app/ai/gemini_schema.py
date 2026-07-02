"""
Convierte los JSON Schemas definidos en app/ai/tools.py (type en
minúscula, "additionalProperties" para mapas de clave libre, etc. —
formato genérico que también entiende Anthropic) al subconjunto de
schema que espera la API de Gemini para function calling (type en
MAYÚSCULA: OBJECT / STRING / NUMBER / INTEGER / BOOLEAN / ARRAY).

Gemini no rellena de forma confiable los OBJECT libres con
additionalProperties. Para esos casos los representamos como ARRAY de
objetos con forma fija {"key", "value"}; al volver de Gemini,
normalize_gemini_args reconstruye el diccionario plano que esperan los
solvers.

Este archivo es la ÚNICA pieza nueva de este tipo: tools.py se queda
como la fuente de verdad de los 6 modelos (uno por tipo de ejercicio) y
este módulo solo lo traduce al dialecto de Gemini.
"""
from __future__ import annotations

import json
from typing import Any

_TYPE_MAP = {
    "object": "OBJECT",
    "array": "ARRAY",
    "string": "STRING",
    "number": "NUMBER",
    "integer": "INTEGER",
    "boolean": "BOOLEAN",
}


def _convert_value_schema(node: Any) -> dict[str, Any]:
    if isinstance(node, dict):
        return _convert_schema(node)
    if node is True:
        # Fallback permisivo para additionalProperties: True.
        # Gemini necesita un tipo concreto, así que usamos STRING y
        # luego normalizamos/coaccionamos al volver.
        return {"type": "STRING"}
    return {"type": "STRING"}


def _convert_schema(node: Any) -> Any:
    if not isinstance(node, dict):
        return node

    converted: dict = {}
    json_type = node.get("type")

    if json_type in _TYPE_MAP:
        converted["type"] = _TYPE_MAP[json_type]
    if "description" in node:
        converted["description"] = node["description"]
    if "enum" in node:
        converted["enum"] = node["enum"]

    if json_type == "object":
        properties = node.get("properties")
        additional = node.get("additionalProperties")

        if properties:
            converted["properties"] = {key: _convert_schema(value) for key, value in properties.items()}
            if "required" in node:
                converted["required"] = node["required"]
        elif additional is not None:
            # Mapa de clave libre, ej. coefficients = {"x1": 5, "x2": 3}.
            # Gemini no rellena bien OBJECT libres, así que lo exponemos
            # como una lista de {key, value} y normalizamos al volver.
            converted = {
                "type": "ARRAY",
                "description": converted.get("description", ""),
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "key": {"type": "STRING"},
                        "value": _convert_value_schema(additional),
                    },
                    "required": ["key", "value"],
                },
            }

    elif json_type == "array":
        items = node.get("items")
        if items is not None:
            converted["items"] = _convert_schema(items)

    return converted


def to_gemini_function_declarations(tools: list[dict]) -> list[dict]:
    """tools: lista con formato {"name", "description", "input_schema"}."""
    declarations = []
    for tool in tools:
        declarations.append(
            {
                "name": tool["name"],
                "description": tool.get("description", ""),
                "parameters": _convert_schema(tool["input_schema"]),
            }
        )
    return declarations


def _coerce_scalar_value(value: Any) -> Any:
    if not isinstance(value, str):
        return value

    text = value.strip()
    if text == "":
        return value

    lower = text.lower()
    if lower == "true":
        return True
    if lower == "false":
        return False
    if lower == "null":
        return None

    try:
        if "." in text or "e" in lower:
            number = float(text)
            return number
        return int(text)
    except ValueError:
        try:
            return json.loads(text)
        except Exception:  # noqa: BLE001
            return value


def normalize_gemini_args(original_schema: Any, args: Any) -> Any:
    """
    Reconstruye la forma original del schema de tools.py a partir de los
    args devueltos por Gemini.

    - objects con additionalProperties convertidos a arrays de {key,value}
      vuelven a ser dicts planos.
    - arrays se recorren recursivamente.
    - si algo no encaja, se devuelve tal cual para no romper el flujo.
    """
    if not isinstance(original_schema, dict):
        return args

    schema_type = original_schema.get("type")

    if schema_type == "object":
        properties = original_schema.get("properties") or {}
        additional = original_schema.get("additionalProperties")

        if isinstance(args, list) and additional is not None:
            recovered: dict[str, Any] = {}
            for item in args:
                if not isinstance(item, dict) or "key" not in item:
                    return args
                key = item.get("key")
                if not isinstance(key, str):
                    return args
                value_schema = additional if isinstance(additional, dict) else None
                raw_value = item.get("value")
                recovered[key] = normalize_gemini_args(value_schema, raw_value) if value_schema else _coerce_scalar_value(raw_value)
            return recovered

        if not isinstance(args, dict):
            return args

        recovered_dict: dict[str, Any] = {}

        for key, prop_schema in properties.items():
            if key in args:
                recovered_dict[key] = normalize_gemini_args(prop_schema, args[key])

        # Conservamos cualquier campo extra que Gemini haya devuelto.
        for key, value in args.items():
            if key in recovered_dict:
                continue
            if isinstance(additional, dict):
                recovered_dict[key] = normalize_gemini_args(additional, value)
            else:
                recovered_dict[key] = value

        return recovered_dict

    if schema_type == "array":
        items_schema = original_schema.get("items")
        if not isinstance(args, list):
            return args
        if items_schema is None:
            return args
        return [normalize_gemini_args(items_schema, item) for item in args]

    return args
