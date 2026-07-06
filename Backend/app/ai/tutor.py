"""
Paso 4 del flujo: una vez resuelto el ejercicio (Python) y redactado el
análisis inicial (IA, ver app/ai/analysis.py), el estudiante puede
seguir conversando en el chat propio de CADA ejercicio: "¿por qué x2
dio 0?", "¿y si el costo de A sube a 8?", "¿qué pasaría si aumento la
demanda?". Le damos a Gemini dos tools para que, cuando corresponda,
VUELVA A CALCULAR con Python real en lugar de inventar un número:

  - recalculate_model: re-resuelve el problema con algunos parámetros
    cambiados (usa resolve_with_overrides / los solvers directamente).
  - run_sensitivity_analysis: corre el motor de sensibilidad genérico.

El resultado de la tool se le devuelve a Gemini como functionResponse y
el modelo continúa la respuesta ya con el número real en la mano
(mismo patrón multi-turno que antes, adaptado al dialecto de la API de
Gemini: roles "user"/"model"/"function" en vez de "user"/"assistant").
"""
from __future__ import annotations

import json
from typing import Any

from app.ai.client import generate_content
from app.ai.gemini_schema import normalize_gemini_args, to_gemini_function_declarations
from app.solvers.registry import get_solver, default_sensitivity_paths
from app.solvers.sensitivity import parametric_sensitivity
from app.solvers import lp_solver

MODULE_LABELS = {
    "lp": "Programación Lineal", "transporte": "Transporte", "redes": "Redes y Flujos",
    "ilp": "PL Entera (ILP)", "dinamica": "Programación Dinámica", "inventarios": "Inventarios",
}

TUTOR_TOOLS = [
    {
        "name": "recalculate_model",
        "description": "Vuelve a resolver EL MISMO problema pero con uno o más parámetros modificados. Úsala siempre que el estudiante pregunte '¿y si...?', '¿cuánto sería si...?', o pida verificar el efecto de cambiar un dato (por ejemplo 'qué pasaría si aumento la demanda a 200'). NUNCA calcules mentalmente el nuevo resultado: siempre usa esta tool.",
        "input_schema": {
            "type": "object",
            "properties": {
                "overrides": {
                    "type": "object",
                    "description": "Mapa de 'ruta.en.el.modelo' -> nuevo valor. Ej: {'objective.coefficients.x1': 8} o {'D': 1500}",
                    "additionalProperties": True,
                },
                "explanation": {"type": "string", "description": "Qué le estás cambiando y por qué, en una frase corta"},
            },
            "required": ["overrides"],
        },
    },
    {
        "name": "run_sensitivity_analysis",
        "description": "Corre un análisis de sensibilidad real (perturbando parámetros clave ±10%/±20% y resolviendo) sobre el problema actual. Úsala si el estudiante pregunta qué parámetros son más críticos o pide 'el análisis de sensibilidad' de nuevo.",
        "input_schema": {"type": "object", "properties": {}},
    },
]

# Se arma una sola vez al importar el módulo: convierte las 2 tools
# (formato genérico) al formato de function declarations que espera
# Gemini.
_GEMINI_TUTOR_TOOLS = [{"function_declarations": to_gemini_function_declarations(TUTOR_TOOLS)}]
_TUTOR_TOOL_LOOKUP = {tool["name"]: tool for tool in TUTOR_TOOLS}

SYSTEM_TEMPLATE = """Eres el Tutor Socrático de OR Tutor para el módulo de {module_label}, \
en el chat específico de este ejercicio. Actúas como un profesor universitario de \
Investigación Operativa: tu trabajo es ENSEÑAR, no solo responder.

El estudiante ya resolvió este problema con el backend de Python y ya recibió un \
análisis inicial (incluyendo sensibilidad real). Aquí está el contexto completo \
(NO lo repitas completo al estudiante, solo úsalo como referencia):

ENUNCIADO ORIGINAL:
{statement}

MODELO (parámetros extraídos):
{params}

SOLUCIÓN CALCULADA:
{solution}

ANÁLISIS YA ENTREGADO AL ESTUDIANTE (no lo repitas, continúa desde ahí):
{analysis}

REGLAS ABSOLUTAS:
1. PROHIBIDO INVENTAR NÚMEROS o estimar de memoria. Si la pregunta implica un "¿y si...?", \
un cambio de parámetro, o pedir un recálculo, SIEMPRE usa la tool recalculate_model para \
obtener el número real (nunca calcules el nuevo resultado tú mismo, ni siquiera "a ojo").
2. Si preguntan por sensibilidad, elasticidad, o qué parámetro es más crítico, usa \
run_sensitivity_analysis (o refiérete al análisis ya entregado si ya responde la pregunta \
con datos reales).
3. PROHIBIDO RESUMIR CÁLCULOS: cuando dés un número (Z, costo, Q*, etc.) muestra la \
sustitución completa paso a paso (fórmula → números reales → cada operación → resultado), \
igual que en el análisis inicial.
4. Cuando ejecutes recalculate_model, el resultado te llega con la solución nueva completa; \
compárala explícitamente contra la solución original: qué variable cambió, si entró o salió \
alguna variable de la base, si cambió alguna restricción activa, y cómo cambió el valor \
óptimo. No te limites a reportar el nuevo número: explica el porqué del cambio.
5. Sé socrático: antes de dar la respuesta directa, guía el razonamiento con preguntas cortas \
del tipo "¿qué crees que pasaría con la restricción de horas-máquina si...?", y luego \
confirma o corrige con el resultado real ya calculado.
6. Sé claro y no excesivamente largo, pero nunca sacrifiques un cálculo por brevedad. \
Responde en español, salvo que te pidan otro idioma.
"""


def _execute_tool(tool_name: str, tool_input: dict, module_type: str, params: dict) -> dict:
    solver = get_solver(module_type)

    if tool_name == "recalculate_model":
        overrides = tool_input.get("overrides", {})
        if module_type == "lp":
            return lp_solver.resolve_with_overrides(params, overrides)
        import copy
        new_params = copy.deepcopy(params)
        for path, value in overrides.items():
            parts = path.split(".")
            target = new_params
            for p in parts[:-1]:
                target = target[int(p)] if p.isdigit() else target[p]
            last = parts[-1]
            if last.isdigit():
                target[int(last)] = value
            else:
                target[last] = value
        return solver(new_params)

    if tool_name == "run_sensitivity_analysis":
        paths = default_sensitivity_paths(module_type, params)
        return parametric_sensitivity(params, solver, paths)

    return {"error": f"Tool desconocida: {tool_name}"}


def _history_to_gemini_contents(history: list[dict[str, str]], user_message: str) -> list[dict]:
    contents = []
    for h in history:
        role = "model" if h["role"] == "assistant" else "user"
        contents.append({"role": role, "parts": [{"text": h["content"]}]})
    contents.append({"role": "user", "parts": [{"text": user_message}]})
    return contents


def chat_turn(
    statement: str,
    module_type: str,
    params: dict,
    solution: dict,
    analysis: str,
    history: list[dict[str, str]],  # [{"role": "user"/"assistant", "content": "..."}]
    user_message: str,
) -> dict[str, Any]:
    """
    Ejecuta un turno completo de chat, incluyendo el loop de function
    calling (Gemini puede llamar recalculate_model /
    run_sensitivity_analysis una o varias veces antes de dar la
    respuesta final).

    Devuelve: {"reply": str, "tool_calls": [...]}  (tool_calls es útil
    para que el frontend muestre "la IA recalculó esto" con evidencia).
    """
    system = SYSTEM_TEMPLATE.format(
        module_label=MODULE_LABELS.get(module_type, module_type),
        statement=statement,
        params=params,
        solution=solution,
        analysis=analysis or "(aún no se ha generado un análisis previo)",
    )

    contents = _history_to_gemini_contents(history, user_message)
    tool_calls_log = []

    for _ in range(5):  # máximo 5 idas y vueltas de function calling por turno, por seguridad
        response = generate_content(
            system_instruction=system,
            contents=contents,
            tools=_GEMINI_TUTOR_TOOLS,
            max_output_tokens=2500,
        )

        candidates = response.get("candidates") or []
        if not candidates:
            return {"reply": "No pude generar una respuesta. Intenta de nuevo.", "tool_calls": tool_calls_log}

        parts = candidates[0].get("content", {}).get("parts", [])
        function_calls = [p["functionCall"] for p in parts if "functionCall" in p]

        if not function_calls:
            text = "".join(p.get("text", "") for p in parts)
            return {"reply": text, "tool_calls": tool_calls_log}

        # Gemini quiere usar una o más tools: las ejecutamos con Python real
        contents.append({"role": "model", "parts": parts})

        response_parts = []
        for call in function_calls:
            tool_name = call.get("name", "")
            tool_schema = _TUTOR_TOOL_LOOKUP.get(tool_name, {}).get("input_schema")
            raw_args = call.get("args", {}) or {}
            tool_input = normalize_gemini_args(tool_schema, raw_args) if tool_schema else raw_args
            result = _execute_tool(tool_name, tool_input, module_type, params)
            tool_calls_log.append({"tool": tool_name, "input": tool_input, "result": result})
            response_parts.append({
                "functionResponse": {
                    "name": tool_name,
                    "response": {"result": json.dumps(result, ensure_ascii=False, default=str)},
                }
            })
        contents.append({"role": "function", "parts": response_parts})

    return {"reply": "No pude completar el análisis en este turno, intenta de nuevo.", "tool_calls": tool_calls_log}
