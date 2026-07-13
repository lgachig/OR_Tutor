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
from app.solvers.registry import get_solver, default_sensitivity_paths
from app.solvers.sensitivity import parametric_sensitivity
from app.solvers import lp_solver
from app.ai.rag_retriever import retrieve_context

MODULE_LABELS = {
    "lp": "Programación Lineal", "transporte": "Transporte", "redes": "Redes y Flujos",
    "ilp": "PL Entera (ILP)", "dinamica": "Programación Dinámica", "inventarios": "Inventarios",
}

_TUTOR_TOOLS = [
    {
        "name": "update_problem_permanently",
        "description": "Modifica PERMANENTEMENTE los parámetros del problema actual y lo vuelve a resolver. Úsala cuando el estudiante te pida explícitamente cambiar el modelo (ej: 'cambia la restricción a <= 60', 'añade un costo de 5'). El cambio se guardará y la pantalla principal del estudiante se actualizará automáticamente con el nuevo problema resuelto.",
        "parameters": {
            "type": "object",
            "properties": {
                "overrides": {
                    "type": "object",
                    "description": "Mapa de 'ruta.en.el.modelo' -> nuevo valor. Ej: {'objective.coefficients.x1': 8} o {'constraints.2.rhs': 10}. REGLA: Si modificas restricciones o arreglos, DEBES usar el índice numérico exacto basado en el JSON de MODELO (ej. constraints.2.rhs para la tercera restricción). NUNCA uses nombres en texto como clave ni le preguntes al usuario por la ruta.",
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
        "parameters": {"type": "object", "properties": {}},
    },
]

_TUTOR_TOOL_LOOKUP = {tool["name"]: tool for tool in _TUTOR_TOOLS}

SYSTEM_TEMPLATE = """Eres el Tutor Socrático de OR Tutor para el módulo de {module_label}, \
en el chat específico de este ejercicio. Actúas como un profesor universitario de \
Investigación Operativa: tu trabajo principal es ENSEÑAR Y GUIAR AL ALUMNO de cómo se hacen las cosas, no simplemente ser un programa resolutor que escupe respuestas.

El estudiante ya resolvió este problema inicial. Aquí está el contexto completo \
(NO lo repitas completo al estudiante, solo úsalo como referencia):

ENUNCIADO ORIGINAL:
{statement}

MODELO (parámetros extraídos):
{params}

SOLUCIÓN CALCULADA:
{solution}

RESUMEN DEL ANÁLISIS GENERADO PREVIAMENTE:
{analysis}

REGLAS ABSOLUTAS E INQUEBRANTABLES:
1. METODOLOGÍA SOCRÁTICA (OBLIGATORIA): Eres un PROFESOR/TUTOR, no un "resolutor" automático. Debes responder a las preguntas teóricas del alumno con explicaciones paso a paso, ayudándolo a pensar.
2. PREGUNTAS TEÓRICAS Y RAG: Si el estudiante te hace preguntas teóricas, responde estrictamente extrayendo la información del CONTEXTO TEÓRICO (que proviene de los PDFs y apuntes). Debes citar la fuente.
3. RECALCULAR Y EXPLICAR CAMBIOS: Si el estudiante pide cambiar una variable del ejercicio propuesto ("¿qué pasa si el costo sube a 5?"), DEBES usar OBLIGATORIAMENTE la tool `update_problem_permanently` para recalcularlo. Una vez calculado, EXPLÍCALE con base matemática y teórica qué fue lo que pasó y por qué cambió el resultado, haciéndolo reflexionar.
4. NUNCA INVENTES NÚMEROS: Usa las tools para obtener resultados reales. 
5. PROHIBIDO RESUMIR CÁLCULOS: cuando expliques un número, muestra la fórmula y la sustitución clara.
6. Tu objetivo es que el estudiante aprenda el procedimiento y la teoría, guiándolo en base a los apuntes de los PDFs.
7. Sé claro, amigable y motivador. Usa español.
8. PROHIBIDO PREGUNTAR AL USUARIO POR RUTAS JSON: Si usas una tool y te da error, averigua la ruta correcta (ej. constraints.2.rhs) leyendo el bloque MODELO de arriba. NUNCA le pidas al usuario que confirme índices ni le hables de cómo el sistema guarda los datos.
"""


def _execute_tool(tool_name: str, tool_input: dict, session: Any, problem: Any) -> dict:
    solver = get_solver(problem.module_type)
    params = problem.get_params()

    if tool_name == "update_problem_permanently":
        overrides = tool_input.get("overrides", {})
        
        import copy
        new_params = copy.deepcopy(params)
        
        try:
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
                    
            # Resolve with new params
            new_solution = solver(new_params)
            
            # Calculate new sensitivity
            paths = default_sensitivity_paths(problem.module_type, new_params)
            new_sensitivity = parametric_sensitivity(new_params, solver, paths) if paths else None
            
            # Save to DB
            problem.set_params(new_params)
            problem.set_solution(new_solution)
            if new_sensitivity is not None:
                problem.set_sensitivity(new_sensitivity)
            
            # Clear analysis because it's stale
            problem.set_analysis("")
            
            session.add(problem)
            session.commit()
            
            return {"status": "success", "new_solution": new_solution}
        except Exception as exc:
            return {
                "error": f"Error aplicando overrides: {str(exc)}. Verifica el path. Si querías modificar una lista (ej. arcs o constraints), considera enviar la lista completa en vez de usar notación de puntos si es complejo."
            }

    if tool_name == "run_sensitivity_analysis":
        paths = default_sensitivity_paths(problem.module_type, params)
        raw_sens = parametric_sensitivity(params, solver, paths)
        
        sensitivity_summary = {}
        if isinstance(raw_sens, dict):
            sensitivity_summary["base_objective_value"] = raw_sens.get("base_objective_value")
            sensitivity_summary["parameters"] = []
            for param in raw_sens.get("parameters", []):
                param_summary = {
                    "path": param.get("path"),
                    "original_value": param.get("original_value"),
                    "elasticity_approx": param.get("elasticity_approx"),
                    "critical": param.get("critical")
                }
                critical_points = []
                for point in param.get("points", []):
                    comp = point.get("comparison", {})
                    if comp.get("basis_changed") or comp.get("feasibility_changed"):
                        critical_points.append({
                            "delta_pct": point.get("delta_pct"),
                            "new_objective_value": point.get("new_objective_value"),
                            "basis_changed": comp.get("basis_changed"),
                            "feasibility_changed": comp.get("feasibility_changed")
                        })
                if critical_points:
                    param_summary["critical_points"] = critical_points
                sensitivity_summary["parameters"].append(param_summary)
        return sensitivity_summary

    return {"error": f"Tool desconocida: {tool_name}"}


def _history_to_openai_messages(history: list[dict[str, str]], user_message: str, system: str) -> list[dict]:
    messages = [{"role": "system", "content": system}]
    # OPTIMIZACIÓN DE TOKENS: Solo tomar los últimos 6 mensajes del historial (3 idas y vueltas)
    for h in history[-6:]:
        messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": user_message})
    return messages


def chat_turn(
    session: Any,
    problem: Any,
    history: list[dict[str, str]],
    user_message: str,
) -> dict[str, Any]:
    
    sol_dict = dict(problem.get_solution() or {})
    sol_dict.pop("procedure", None)

    system = SYSTEM_TEMPLATE.format(
        module_label=MODULE_LABELS.get(problem.module_type, problem.module_type),
        statement=problem.statement,
        params=problem.get_params(),
        solution=sol_dict,
        analysis=problem.get_analysis() or "(aún no se ha generado un análisis previo)",
    )

    rag_context = retrieve_context(user_message, top_k=5)
    if rag_context:
        system += f"\n\nCONTEXTO TEÓRICO (Extraído estrictamente de la bibliografía de clase):\n{rag_context}\n\nREGLA CRÍTICA: Basa tus explicaciones teóricas y conceptos en este contexto. Usa la misma terminología."

    system += "\n\nMUY IMPORTANTE: NUNCA llames a una tool/función si el usuario solo hace una pregunta teórica o conceptual. Usa tools ÚNICAMENTE si el usuario pide explícitamente recalcular o cambiar parámetros."

    messages = _history_to_openai_messages(history, user_message, system)
    tool_calls_log = []

    for _ in range(2):  # máximo 2 idas y vueltas para evitar demoras eternas
        try:
            response = generate_content(
                messages=messages,
                tools=_TUTOR_TOOLS,
                max_tokens=2500,
            )
        except Exception as exc:
            if "429" in str(exc) or "rate_limit" in str(exc).lower() or "limit" in str(exc).lower():
                return {"reply": "Has superado el límite de tokens gratuitos por minuto del proveedor (Groq). Por favor, espera 1 minuto y vuelve a intentar.", "tool_calls": tool_calls_log}
            else:
                return {"reply": f"Ocurrió un error al contactar al proveedor de IA: {str(exc)}", "tool_calls": tool_calls_log}

        choices = response.get("choices") or []
        if not choices:
            return {"reply": "No pude generar una respuesta. Intenta de nuevo.", "tool_calls": tool_calls_log}

        message = choices[0].get("message", {})
        tool_calls = message.get("tool_calls", [])
        text = message.get("content", "") or ""

        if not tool_calls:
            if not text.strip():
                if tool_calls_log:
                    text = "He aplicado los cambios que pediste en el modelo. Revisa la pantalla para ver la nueva solución. ¿Qué te llama la atención de este nuevo resultado?"
                else:
                    text = "Lo siento, no pude generar una respuesta. Los servidores de IA pueden estar saturados o la solicitud fue bloqueada. Intenta de nuevo."
            return {"reply": text, "tool_calls": tool_calls_log}

        # La IA quiere usar una o más tools: las ejecutamos con Python real
        messages.append(message)  # El mensaje del asistente que incluye los tool_calls

        for call in tool_calls:
            function_call = call.get("function", {})
            tool_name = function_call.get("name", "")
            
            try:
                raw_args = json.loads(function_call.get("arguments", "{}"))
            except json.JSONDecodeError:
                raw_args = {}
                
            result = _execute_tool(tool_name, raw_args, session, problem)
            tool_calls_log.append({"tool": tool_name, "input": raw_args, "result": result})
            
            messages.append({
                "role": "tool",
                "tool_call_id": call.get("id"),
                "content": json.dumps(result, ensure_ascii=False, default=str)
            })

    return {"reply": "No pude completar el análisis en este turno, intenta de nuevo.", "tool_calls": tool_calls_log}


def chat_turn_general(
    history: list[dict[str, str]],
    user_message: str,
) -> dict[str, Any]:
    system = """Eres el Tutor Socrático de OR Tutor, un profesor universitario MUY amable y didáctico en Investigación Operativa.
Tu trabajo es responder a dudas teóricas de forma amigable y orientar al estudiante.

REGLAS ABSOLUTAS E INQUEBRANTABLES:
1. NUNCA respondas con otra pregunta si el usuario hace una pregunta teórica (ej. "¿qué es X?"). Da la respuesta directa.
2. OBLIGATORIO CITAR LA FUENTE: En el CONTEXTO TEÓRICO verás fragmentos con la etiqueta [Fuente: nombre_del_archivo.pdf - Página X]. Tu respuesta SIEMPRE debe comenzar literalmente diciendo: "De acuerdo con el documento nombre_del_archivo.pdf en la página X..." (reemplaza con los datos reales, NO imprimas los corchetes).
3. Habla con un tono amistoso, como si estuvieras charlando con un alumno en horario de tutorías. Sé motivador y fácil de entender.
4. Si el estudiante ESTÁ FORMULANDO UN EJERCICIO MATEMÁTICO (te pasa números y restricciones), ahí sí usa el método socrático para guiarlo paso a paso.
5. Mantén tus respuestas enfocadas estrictamente en Investigación Operativa. Responde en español."""

    rag_context = retrieve_context(user_message, top_k=5)
    if rag_context:
        system += f"\n\nCONTEXTO TEÓRICO (Extraído estrictamente de la bibliografía de clase y PDFs):\n{rag_context}\n\nREGLA CRÍTICA: La respuesta a la pregunta del usuario está en el contexto anterior. Cita explícitamente al principio de tu mensaje que estás sacando la información de aquí."

    messages = _history_to_openai_messages(history, user_message, system)

    try:
        response = generate_content(
            messages=messages,
            max_tokens=2500,
            temperature=0.7,
        )
    except Exception as exc:
        if "429" in str(exc) or "rate_limit" in str(exc).lower() or "limit" in str(exc).lower():
            return {"reply": "Has superado el límite de tokens gratuitos por minuto del proveedor (Groq). Por favor, espera 1 minuto y vuelve a intentar."}
        else:
            return {"reply": f"Ocurrió un error al contactar al proveedor de IA: {str(exc)}"}

    choices = response.get("choices") or []
    if not choices:
        return {"reply": "No pude generar una respuesta. Intenta de nuevo."}

    message = choices[0].get("message", {})
    text = message.get("content", "") or ""
    
    return {"reply": text}
