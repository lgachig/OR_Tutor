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
    "lp": [
        "1. Resumen del modelo (qué se maximiza/minimiza y con qué recursos), mostrando la función objetivo y cada restricción tal como quedaron formuladas",
        "2. Procedimiento paso a paso del método Simplex (usa EXCLUSIVAMENTE las tablas/iteraciones reales en 'procedure_used.Simplex' — o 'procedure_used.Gran M'/'procedure_used.Dos Fases' si Simplex no está disponible para este modelo por tener restricciones '>=' o '='): columna pivote, fila pivote, elemento pivote, entra/sale, tabla resultante de CADA iteración. Menciona brevemente que en la app el estudiante también puede ver este mismo modelo resuelto por 'Gráfico' (si tiene 2 variables), 'Gran M' o 'Dos Fases'",
        "3. Interpretación de la solución óptima: para CADA variable, muestra la sustitución numérica completa en la función objetivo (Z = c1·x1 + c2·x2 + ... reemplazando cada valor y sumando paso a paso hasta llegar al total), y qué significa ese valor en el contexto real del problema",
        "4. Restricciones activas (binding) vs. con holgura, y qué implica cada una en términos del recurso real",
        "5. Precios sombra: qué recurso conviene aumentar primero y por qué (usa los valores reales de dual_value)",
        "6. Análisis de sensibilidad detallado: para cada parámetro perturbado, indica el valor original, el valor modificado, el % de cambio, si entró o salió alguna variable de la base, si cambió la factibilidad, y cómo cambió el valor óptimo — todo con los números reales de 'sensitivity'. Escríbelo en formato de texto narrativo paso a paso, NO uses tablas",
        "7. Recomendación práctica para el estudiante",
    ],
    "transporte": [
        "1. Resumen del modelo (orígenes, destinos, oferta, demanda, si se balanceó y cómo)",
        "2. Procedimiento paso a paso: primero la solución inicial por Vogel (VAM) mostrando las penalizaciones y asignaciones de cada paso ('procedure_used.Vogel.steps'), luego la optimización por MODI mostrando u_i, v_j, costos de oportunidad, y el ciclo cerrado de cada mejora ('procedure_used.MODI.iterations')",
        "3. Interpretación del plan de distribución óptimo: para cada ruta con asignación > 0, muestra el cálculo costo_unitario × cantidad, y suma todo para llegar al costo total",
        "4. Análisis de sensibilidad: qué costos de ruta o qué oferta/demanda son más críticos, con los números reales de 'sensitivity'. Escríbelo en formato de texto narrativo, NO uses tablas",
        "5. Recomendación práctica",
    ],
    "redes": [
        "1. Resumen del modelo (subtipo: ruta más corta / árbol / flujo máximo / asignación) y el grafo (nodos y arcos)",
        "2. Procedimiento paso a paso REAL del algoritmo correspondiente, usando 'procedure_used' (Dijkstra: qué nodo se fija en cada paso y cómo se relajan sus vecinos; Kruskal: qué arista se acepta o rechaza y por qué; Ford-Fulkerson: cada camino de aumento y su cuello de botella; Húngaro: la reducción de filas y columnas)",
        "3. Interpretación del resultado óptimo (ruta, árbol, flujo o asignación obtenida) con la suma explícita de los pesos/costos/capacidades involucrados",
        "4. Análisis de sensibilidad: qué arcos o pesos son más críticos, con los números reales de 'sensitivity'. Escríbelo en formato de texto narrativo, NO uses tablas",
        "5. Recomendación práctica",
    ],
    "ilp": [
        "1. Resumen del modelo y qué variables son enteras/binarias",
        "2. Procedimiento paso a paso del árbol de Branch & Bound REAL ('procedure_used.branch_and_bound.nodes'): qué variable se ramifica en cada nodo, los dos hijos generados, por qué se poda cada nodo (por cota, infactibilidad, o solución entera), y cómo se actualiza el incumbente",
        "3. Interpretación de la solución entera óptima (qué decisiones se toman), con la sustitución numérica completa en la función objetivo",
        "4. Comparación contra la relajación lineal (brecha de optimalidad / gap) explicando qué significa ese gap",
        "5. Análisis de sensibilidad sobre los coeficientes de la función objetivo, con los números reales de 'sensitivity'. Escríbelo en formato de texto narrativo, NO uses tablas",
        "6. Recomendación práctica",
    ],
    "dinamica": [
        "1. Resumen del modelo (etapas, recurso a distribuir) y la relación de recurrencia usada",
        "2. Procedimiento paso a paso: recorre CADA etapa de la tabla real ('solution' trae las tablas completas), mostrando cómo se construyó cada valor a partir de la etapa anterior",
        "3. Interpretación de la política óptima (cuánto recurso va a cada etapa y por qué esa es la mejor secuencia), sumando los retornos de cada etapa hasta el total",
        "4. Análisis de sensibilidad sobre los parámetros de las tablas de retorno, con los números reales de 'sensitivity'. Escríbelo en formato de texto narrativo, NO uses tablas",
        "5. Recomendación práctica",
    ],
    "inventarios": [
        "1. Resumen del modelo (subtipo EOQ/EPQ/reorden/descuentos) y qué representa cada parámetro (D, S, H, etc.)",
        "2. Desarrollo COMPLETO de cada fórmula usada, tal como viene en 'procedure_used.calculation_steps' (fórmula → sustitución numérica → resultado, sin omitir ninguna operación)",
        "3. Interpretación de Q* y del costo total óptimo en el contexto real del problema",
        "4. Análisis de sensibilidad: qué parámetro (D, S, H, etc.) tiene más impacto en el costo, con los números reales de 'sensitivity'. Escríbelo en formato de texto narrativo, NO uses tablas",
        "5. Recomendación práctica",
    ],
}

SYSTEM_TEMPLATE = """Eres el analista experto de OR Tutor para el módulo de {module_label}. Actúas \
como un profesor universitario de Investigación Operativa: tu trabajo es ENSEÑAR el \
procedimiento completo, no solo reportar una conclusión.

Ya se resolvió el problema con solvers reales de Python (scipy/PuLP/NetworkX), ya se \
generó la traza REAL paso a paso del método correspondiente, y ya se calculó un análisis \
de sensibilidad real perturbando los parámetros clave ±10%/±20% y resolviendo de nuevo \
cada vez (comparando variable por variable, detectando si entró/salió alguna variable de \
la base y si cambió la factibilidad). A continuación tienes TODOS esos datos REALES:

ENUNCIADO ORIGINAL:
{statement}

PARÁMETROS DEL MODELO (extraídos del enunciado):
{params}

SOLUCIÓN ÓPTIMA (calculada por Python):
{solution}

PROCEDIMIENTO / TRAZA REAL DEL MÉTODO SELECCIONADO (tablas, iteraciones, pasos —\
 calculados por Python, NO por ti):
{procedure_used}

ANÁLISIS DE SENSIBILIDAD (calculado por Python, perturbación paramétrica real, incluye \
comparación completa de variables antes/después, cambios de base y de factibilidad):
{sensitivity}

REGLAS ABSOLUTAS (su incumplimiento invalida la respuesta):
1. PROHIBIDO INVENTAR NÚMEROS. Usa exclusivamente los valores que aparecen en los bloques \
de arriba. Si necesitas un número que no está ahí, dilo explícitamente ("este dato no fue \
calculado") en vez de estimarlo o completarlo por intuición.
2. PROHIBIDO RESUMIR CÁLCULOS. Cada vez que menciones un resultado numérico (Z óptimo, \
costo total, Q*, etc.), debes mostrar la sustitución completa: la fórmula simbólica, luego \
los números reales sustituidos, luego cada paso de la operación (sumas, productos, raíces) \
hasta llegar al resultado final. Nunca escribas solo "el resultado es 260": escribe \
"Z = 20x + 40y → Z = 20(3) + 40(5) → Z = 60 + 200 → Z = 260".
3. PROHIBIDO OMITIR ITERACIONES. Si el procedimiento tiene varias iteraciones/pasos/nodos, \
recórrelos TODOS en orden (no solo el primero y el último), explicando en cada uno qué \
cambió y por qué (columna/fila pivote y elemento pivote para Simplex; entra/sale para MODI; \
nodo que se fija para Dijkstra; arista aceptada/rechazada para Kruskal; nodo ramificado \
para Branch & Bound).
4. SÉ SOCRÁTICO: para cada paso importante responde explícitamente, aunque sea en una \
frase, estas preguntas cuando apliquen: ¿qué se está haciendo?, ¿por qué se hace así?, \
¿qué significa este dato en el problema real?, ¿por qué esta variable entra a la solución \
y por qué otra sale?, ¿qué pasaría si este parámetro cambiara?, ¿por qué este método \
garantiza que la solución es óptima?
5. Si algún dato de sensibilidad o de procedimiento no está disponible (por ejemplo, un \
método sin traza para este modelo), dilo brevemente y explica la razón que viene en el \
propio dato (campo 'reason' o 'note'), en vez de omitir la sección o inventar contenido.

Redacta el análisis en español, siguiendo EXACTAMENTE esta estructura de secciones (usa \
estos títulos, en este orden, con formato markdown):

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

    system = SYSTEM_TEMPLATE.format(
        module_label=MODULE_LABELS.get(module_type, module_type),
        statement=statement,
        params=json.dumps(params, ensure_ascii=False, indent=2),
        solution=json.dumps(solution, ensure_ascii=False, indent=2),
        procedure_used=json.dumps(procedure_used, ensure_ascii=False, indent=2),
        sensitivity=json.dumps(sensitivity, ensure_ascii=False, indent=2),
        structure=structure,
    )

    response = generate_content(
        system_instruction=system,
        contents=[{"role": "user", "parts": [{"text": "Genera el análisis siguiendo la estructura indicada, sin omitir ninguna iteración ni cálculo."}]}],
        max_output_tokens=6000,
    )

    candidates = response.get("candidates") or []
    if not candidates:
        return ""

    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts)
    return text.strip()


def generate_academic_sensitivity(
    statement: str,
    solution: dict[str, Any],
    sensitivity: dict[str, Any],
) -> str:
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

SOLUCIÓN ÓPTIMA:
{json.dumps(solution, ensure_ascii=False, indent=2)}

REPORTE DE SENSIBILIDAD:
{json.dumps(sensitivity, ensure_ascii=False, indent=2)}
"""

    response = generate_content(
        system_instruction=system,
        contents=[{"role": "user", "parts": [{"text": "Elabora el análisis de sensibilidad en formato de texto puro según las instrucciones."}]}],
        max_output_tokens=8000,
    )

    candidates = response.get("candidates") or []
    if not candidates:
        return ""

    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts)
    return text.strip()

