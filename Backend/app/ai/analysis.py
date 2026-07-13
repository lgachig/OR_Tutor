"""
Paso 3 del flujo (automático, justo después de resolver):

  Python ya calculó la solución óptima, la traza REAL del método
  seleccionado (tablas de Simplex/Gran M/Dos Fases, VAM/MODI, Dijkstra/
  Kruskal/Ford-Fulkerson/Húngaro, Branch & Bound, o las fórmulas de
  inventarios con su sustitución numérica) y el análisis de sensibilidad
  paramétrica real (perturbando cada parámetro clave y resolviendo de
  nuevo, comparando variable por variable). Este módulo le pasa TODO
  eso a Gemini para que redacte una interpretación pedagógica y
  socrática, distinta según el tipo de módulo.

  Gemini NUNCA recalcula ni inventa números aquí: solo interpreta,
  explica y DESARROLLA en palabras (mostrando cada operación) los que
  ya vienen de scipy/PuLP/NetworkX. Esto evita que la IA "invente"
  cifras y garantiza que el análisis mostrado al estudiante sea fiel al
  resultado real de resolver (y perturbar) el modelo.
"""
from __future__ import annotations

import json
from typing import Any

from app.ai.client import generate_content

MODULE_LABELS = {
    "lp": "Programación Lineal",
    "transporte": "Transporte",
    "redes": "Redes y Flujos",
    "ilp": "Programación Lineal Entera (ILP)",
    "dinamica": "Programación Dinámica",
    "inventarios": "Gestión de Inventarios",
}

# Estructura pedagógica esperada por tipo de módulo. Gemini debe seguir
# estas secciones (en ese orden) para que el frontend siempre reciba un
# análisis con la forma que el módulo correspondiente necesita.
MODULE_STRUCTURE = {
    "lp": ["1. Resumen de la solución óptima y objetivo", "2. Análisis de sensibilidad (recursos críticos y rangos)"],
    "transporte": ["1. Plan de distribución óptimo y costo total", "2. Sensibilidad (rutas críticas)"],
    "redes": ["1. Ruta/Flujo/Árbol óptimo y costo/valor total", "2. Arcos críticos o sensibles"],
    "ilp": ["1. Decisión óptima entera y valor de la función objetivo", "2. Análisis de sensibilidad rápido"],
    "dinamica": ["1. Política óptima y retorno total", "2. Sensibilidad rápida"],
    "inventarios": ["1. Política de pedido (Q*) y costo total", "2. Sensibilidad de los parámetros"],
}

SYSTEM_TEMPLATE = """Eres el analista experto de OR Tutor para el módulo de {module_label}.

Ya se resolvió el problema con solvers reales de Python. A continuación tienes los resultados:

ENUNCIADO ORIGINAL:
{statement}

PARÁMETROS DEL MODELO:
{params}

SOLUCIÓN ÓPTIMA:
{solution}

TRAZA DEL PROCEDIMIENTO MATEMÁTICO (cálculos reales paso a paso):
{procedure_used}

ANÁLISIS DE SENSIBILIDAD (calculado por Python):
{sensitivity}

REGLAS ABSOLUTAS:
1. SÉ EXTREMADAMENTE CONCISO Y RÁPIDO. Escribe máximo 2 o 3 párrafos en total.
2. NO EXPLIQUES EL PROCEDIMIENTO PASO A PASO. Ve directo al grano: cuál es la solución, el valor óptimo, y qué parámetros del análisis de sensibilidad son los más críticos.
3. El objetivo es dar un resumen ejecutivo rápido. Deja que el usuario pregunte en el chat interactivo si quiere profundizar en el procedimiento o teoría.
4. Redacta el análisis en español usando EXACTAMENTE estos títulos:

{structure}
"""


def generate_analysis(
    statement: str,
    module_type: str,
    params: dict[str, Any],
    solution: dict[str, Any],
    sensitivity: dict[str, Any],
    procedure_used: dict[str, Any] | None = None,
) -> str:
    """
    Llama a Gemini UNA vez (sin tools) para redactar el análisis
    estructurado. Requiere GEMINI_API_KEY configurada; si no está,
    propaga el error (ver app/ai/client.py) para que la ruta lo maneje.

    `procedure_used` es la traza real del método seleccionado (p.ej.
    solution["procedures"][method] para LP, o solution["procedure"]
    para redes/inventarios/ILP) — si no se pasa explícitamente, se
    intenta extraer de `solution` automáticamente.
    """
    structure = "\n".join(MODULE_STRUCTURE.get(module_type, MODULE_STRUCTURE["lp"]))

    if procedure_used is None:
        procedure_used = (
            solution.get("procedures")
            or solution.get("procedure")
            or solution.get("branch_and_bound")
            or solution.get("calculation_steps")
            or {}
        )

    # Reducir drásticamente el tamaño del reporte de sensibilidad para ahorrar tokens (TPM)
    sensitivity_summary = {}
    if isinstance(sensitivity, dict):
        sensitivity_summary["base_objective_value"] = sensitivity.get("base_objective_value")
        sensitivity_summary["parameters"] = []
        for param in sensitivity.get("parameters", []):
            param_summary = {
                "path": param.get("path"),
                "original_value": param.get("original_value"),
                "elasticity_approx": param.get("elasticity_approx"),
                "critical": param.get("critical")
            }
            # Solo incluir los deltas que causan un cambio de base o factibilidad para no abrumar de tokens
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
    else:
        sensitivity_summary = sensitivity

    # Si procedure_used es muy grande, truncarlo para no colapsar la IA local (Ollama)
    proc_str = json.dumps(procedure_used, ensure_ascii=False)
    if len(proc_str) > 2000:
        proc_str = proc_str[:2000] + "\n...[TRUNCADO PARA AHORRAR TOKENS]..."

    system = SYSTEM_TEMPLATE.format(
        module_label=MODULE_LABELS.get(module_type, module_type),
        statement=statement,
        params=json.dumps(params, ensure_ascii=False, indent=2),
        solution=json.dumps(solution, ensure_ascii=False, indent=2),
        procedure_used=proc_str,
        sensitivity=json.dumps(sensitivity_summary, ensure_ascii=False, indent=2),
        structure=structure,
    )

    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": "Genera el análisis siguiendo la estructura indicada. SÉ EXTREMADAMENTE CORTO Y CONCISO. MÁXIMO 150 PALABRAS EN TOTAL."}
    ]

    print("[ANALYSIS] Redactando analisis final...")
    response = generate_content(
        messages=messages,
        max_tokens=600
    )
    print("[ANALYSIS] Analisis completado.")

    choices = response.get("choices") or response.get("candidates") or []
    if not choices:
        return ""

    first = choices[0]
    if "message" in first:
        return str(first["message"].get("content", "")).strip()
    elif "content" in first:
        parts = first.get("content", {}).get("parts", [])
        return "".join(p.get("text", "") for p in parts).strip()
    return ""

def generate_academic_sensitivity(
    statement: str,
    solution: dict[str, Any],
    sensitivity: dict[str, Any],
) -> str:
    solution_summary = {
        k: v
        for k, v in solution.items()
        if k not in ("procedures", "procedure", "branch_and_bound", "calculation_steps")
    }

    # Reducir drásticamente el tamaño del reporte de sensibilidad para ahorrar tokens (TPM)
    sensitivity_summary = {}
    if isinstance(sensitivity, dict):
        sensitivity_summary["base_objective_value"] = sensitivity.get("base_objective_value")
        sensitivity_summary["parameters"] = []
        for param in sensitivity.get("parameters", []):
            param_summary = {
                "path": param.get("path"),
                "original_value": param.get("original_value"),
                "elasticity_approx": param.get("elasticity_approx"),
                "critical": param.get("critical")
            }
            # Solo incluir los deltas que causan un cambio de base o factibilidad para no abrumar de tokens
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
    else:
        sensitivity_summary = sensitivity

    system = f"""Actúa como un experto en Investigación Operativa y Optimización Lineal.

Tu tarea es elaborar un análisis de sensibilidad completamente en formato de texto, redactado de manera técnica, clara, coherente y estructurada. No utilices tablas, listas, viñetas ni repitas los datos del Solver sin interpretación. El resultado debe ser un análisis interpretativo, como el que aparecería en un informe académico o profesional.

A partir de la solución óptima y del reporte de sensibilidad que se te proporcionará, redacta un análisis que explique el significado de los resultados y su impacto en la toma de decisiones.

El análisis debe incluir, cuando la información esté disponible:
1. Una introducción indicando si la solución óptima es estable o robusta frente a cambios en los parámetros del modelo.
2. Interpretación del rango de optimalidad de los coeficientes de la función objetivo, explicando cómo pueden variar los beneficios o costos de las variables sin modificar la solución óptima.
3. Interpretación del rango de factibilidad de las restricciones, indicando cómo pueden variar los recursos disponibles sin alterar la base óptima.
4. Interpretación de las holguras (Slack), explicando qué restricciones están activas (holgura igual a cero) y cuáles presentan recursos ociosos, así como el significado de dichos valores para el problema.
5. Interpretación de los precios sombra (Shadow Price), explicando el efecto que tendría incrementar o disminuir una unidad de cada recurso sobre la función objetivo, siempre dentro del rango permitido.
6. Interpretación de los costos reducidos (Reduced Cost), indicando qué variables no pertenecen a la solución óptima, por qué quedaron fuera y cuánto deberían mejorar sus coeficientes para formar parte de la solución.
7. Una conclusión general indicando qué tan robusta es la solución obtenida, cuáles son los recursos críticos, cuáles presentan excedentes y qué decisiones podrían tomarse con base en el análisis de sensibilidad.

Requisitos importantes:
- No inventes datos.
- Basa todas las afirmaciones únicamente en la información proporcionada.
- No copies literalmente los valores del reporte; interprétalos y explica su significado.
- Si algún dato (como costos reducidos o precios sombra) no está disponible, indícalo y continúa con el resto del análisis.
- Utiliza un lenguaje formal, técnico y propio de un informe universitario de Investigación Operativa.
- Redacta en varios párrafos bien conectados, evitando frases cortas o descripciones superficiales.
- El resultado debe parecer escrito por un analista humano y no por una IA.

ENUNCIADO ORIGINAL:
{statement}

SOLUCIÓN ÓPTIMA (resumen):
{json.dumps(solution_summary, ensure_ascii=False, indent=2)}

REPORTE DE SENSIBILIDAD (resumen):
{json.dumps(sensitivity_summary, ensure_ascii=False, indent=2)}
"""

    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": "Elabora el análisis de sensibilidad en formato de texto puro según las instrucciones."}
    ]

    try:
        response = generate_content(
            messages=messages,
            max_tokens=2000,
        )
    except Exception as exc:
        if "413" in str(exc) or "rate_limit" in str(exc) or "large" in str(exc).lower():
            from app.ai.client import generate_content_gemini
            response = generate_content_gemini(
                messages=messages,
                max_tokens=2000,
            )
        else:
            raise

    choices = response.get("choices") or response.get("candidates") or []
    if not choices:
        return ""

    first = choices[0]
    if "message" in first:
        return str(first["message"].get("content", "")).strip()
    elif "content" in first:
        parts = first.get("content", {}).get("parts", [])
        return "".join(p.get("text", "") for p in parts).strip()
    return ""