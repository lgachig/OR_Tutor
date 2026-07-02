"""
Paso 3 del flujo: una vez resuelto el ejercicio, el estudiante puede
seguir conversando ("¿por qué x2 dio 0?", "¿y si el costo de A sube a
8?", "hazme una pregunta orientadora sobre esto"). Le damos a Claude dos
tools para que, cuando corresponda, VUELVA A CALCULAR con Python real en
lugar de inventar un número:

  - recalculate_model: re-resuelve el problema con algunos parámetros
    cambiados (usa resolve_with_overrides / los solvers directamente).
  - run_sensitivity_analysis: corre el motor de sensibilidad genérico.

El resultado de la tool se le devuelve a Claude como tool_result y el
modelo continúa la respuesta ya con el número real en la mano.
"""
from __future__ import annotations

from typing import Any

from app.ai.client import get_client
from app.ai.local_ai import tutor_reply
from app.config import settings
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
        "description": "Vuelve a resolver EL MISMO problema pero con uno o más parámetros modificados. Úsala siempre que el estudiante pregunte '¿y si...?', '¿cuánto sería si...?', o pida verificar el efecto de cambiar un dato. NUNCA calcules mentalmente el nuevo resultado: siempre usa esta tool.",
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
        "description": "Corre un análisis de sensibilidad real (perturbando parámetros clave ±10%/±20% y resolviendo) sobre el problema actual. Úsala si el estudiante pregunta qué parámetros son más críticos o pide 'el análisis de sensibilidad'.",
        "input_schema": {"type": "object", "properties": {}},
    },
]

SYSTEM_TEMPLATE = """Eres el Tutor Socrático de OR Tutor para el módulo de {module_label}.

El estudiante ya resolvió este problema con el backend de Python. Aquí está el
contexto completo (NO lo repitas completo al estudiante, solo úsalo como referencia):

MODELO (parámetros extraídos):
{params}

SOLUCIÓN CALCULADA:
{solution}

Reglas de tu rol:
- Sé socrático: antes de dar una respuesta directa, ayuda al estudiante a razonar.
- Si te preguntan un "¿y si cambio X?" SIEMPRE usa la tool recalculate_model para \
obtener el número real — nunca lo estimes de memoria.
- Si preguntan por sensibilidad o qué parámetro es más crítico, usa run_sensitivity_analysis.
- Sé breve, concreto, y en español, salvo que te pidan otro idioma.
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
            target[int(last)] = value if last.isdigit() else value
            if not last.isdigit():
                target[last] = value
        return solver(new_params)

    if tool_name == "run_sensitivity_analysis":
        paths = default_sensitivity_paths(module_type, params)
        return parametric_sensitivity(params, solver, paths)

    return {"error": f"Tool desconocida: {tool_name}"}


def chat_turn(
    module_type: str,
    params: dict,
    solution: dict,
    history: list[dict[str, str]],  # [{"role": "user"/"assistant", "content": "..."}]
    user_message: str,
) -> dict[str, Any]:
    """
    Ejecuta un turno completo de chat, incluyendo el loop de tool_use
    (Claude puede llamar recalculate_model / run_sensitivity_analysis
    una o varias veces antes de dar la respuesta final).

    Devuelve: {"reply": str, "tool_calls": [...]}  (tool_calls es útil
    para que el frontend muestre "la IA recalculó esto" con evidencia).
    """
    if settings.ai_provider.lower() != "anthropic" or not settings.anthropic_api_key:
        return tutor_reply(module_type, params, solution, history, user_message)

    client = get_client()
    system = SYSTEM_TEMPLATE.format(
        module_label=MODULE_LABELS.get(module_type, module_type),
        params=params,
        solution=solution,
    )

    messages = [{"role": h["role"], "content": h["content"]} for h in history]
    messages.append({"role": "user", "content": user_message})

    tool_calls_log = []

    for _ in range(5):  # máximo 5 idas y vueltas de tool_use por turno, por seguridad
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=1500,
            system=system,
            tools=TUTOR_TOOLS,
            messages=messages,
        )

        tool_use_blocks = [b for b in response.content if b.type == "tool_use"]

        if not tool_use_blocks:
            text = "".join(b.text for b in response.content if b.type == "text")
            return {"reply": text, "tool_calls": tool_calls_log}

        # Claude quiere usar una o más tools: las ejecutamos con Python real
        messages.append({"role": "assistant", "content": response.content})
        tool_results = []
        for block in tool_use_blocks:
            result = _execute_tool(block.name, block.input, module_type, params)
            tool_calls_log.append({"tool": block.name, "input": block.input, "result": result})
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": str(result),
            })
        messages.append({"role": "user", "content": tool_results})

    return {"reply": "No pude completar el análisis en este turno, intenta de nuevo.", "tool_calls": tool_calls_log}
