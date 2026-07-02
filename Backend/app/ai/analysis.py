"""
Paso 3 del flujo (automático, justo después de resolver):

  Python ya calculó la solución óptima Y el análisis de sensibilidad
  paramétrica real (perturbando cada parámetro clave y resolviendo de
  nuevo). Este módulo le pasa AMBOS resultados reales a Gemini para que
  redacte una interpretación pedagógica estructurada, distinta según
  el tipo de módulo (LP, transporte, redes, ILP, dinámica, inventarios).

  Gemini NUNCA recalcula números aquí: solo interpreta y explica los
  que ya vienen de scipy/PuLP/NetworkX. Esto evita que la IA "invente"
  cifras y garantiza que el análisis de sensibilidad mostrado al
  estudiante sea el resultado real de resolver el modelo perturbado.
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
        "1. Resumen del modelo (qué se maximiza/minimiza y con qué recursos)",
        "2. Interpretación de la solución óptima (valor de cada variable, qué significa en el contexto real)",
        "3. Restricciones activas (binding) vs. con holgura, y qué implica cada una",
        "4. Precios sombra: qué recurso conviene aumentar primero y por qué",
        "5. Análisis de sensibilidad: qué parámetros son más críticos según la elasticidad calculada, y en qué rango sigue siendo válida la base óptima",
        "6. Recomendación práctica para el estudiante",
    ],
    "transporte": [
        "1. Resumen del modelo (orígenes, destinos, si se balanceó)",
        "2. Interpretación del plan de distribución óptimo (qué ruta va a cada destino)",
        "3. Costo total y cómo se compone",
        "4. Análisis de sensibilidad: qué costos de ruta son más críticos",
        "5. Recomendación práctica",
    ],
    "redes": [
        "1. Resumen del modelo (subtipo: ruta más corta / árbol / flujo máximo / asignación)",
        "2. Interpretación del resultado óptimo (ruta, árbol, flujo o asignación obtenida)",
        "3. Análisis de sensibilidad: qué arcos o pesos son más críticos",
        "4. Recomendación práctica",
    ],
    "ilp": [
        "1. Resumen del modelo y qué variables son enteras/binarias",
        "2. Interpretación de la solución entera óptima (qué decisiones se toman)",
        "3. Comparación contra la relajación lineal (brecha de optimalidad / gap)",
        "4. Análisis de sensibilidad sobre los coeficientes de la función objetivo",
        "5. Recomendación práctica",
    ],
    "dinamica": [
        "1. Resumen del modelo (etapas, recurso a distribuir)",
        "2. Interpretación de la política óptima (cuánto recurso va a cada etapa y por qué esa es la mejor secuencia)",
        "3. Análisis de sensibilidad sobre las tablas de retorno",
        "4. Recomendación práctica",
    ],
    "inventarios": [
        "1. Resumen del modelo (subtipo EOQ/EPQ/reorden/descuentos)",
        "2. Interpretación de Q* y del costo total óptimo",
        "3. Análisis de sensibilidad: qué parámetro (D, S, H, etc.) tiene más impacto en el costo",
        "4. Recomendación práctica",
    ],
}

SYSTEM_TEMPLATE = """Eres el analista experto de OR Tutor para el módulo de {module_label}.

Ya se resolvió el problema con solvers reales de Python (scipy/PuLP/NetworkX) y ya se \
calculó un análisis de sensibilidad real perturbando los parámetros clave ±10%/±20% y \
resolviendo de nuevo cada vez. A continuación tienes los datos REALES (no los inventes \
ni los cambies, solo interprétalos):

ENUNCIADO ORIGINAL:
{statement}

PARÁMETROS DEL MODELO (extraídos del enunciado):
{params}

SOLUCIÓN ÓPTIMA (calculada por Python):
{solution}

ANÁLISIS DE SENSIBILIDAD (calculado por Python, perturbación paramétrica real):
{sensitivity}

Redacta el análisis en español, siguiendo EXACTAMENTE esta estructura de secciones \
(usa estos títulos, en este orden, con formato markdown simple):

{structure}

Reglas:
- Usa solamente los números que aparecen arriba. No calcules ni inventes cifras nuevas.
- Sé claro, concreto y pedagógico, como si le explicaras a un estudiante que ya vio la \
teoría pero necesita conectar los números con su significado.
- Si algún dato de sensibilidad no está disponible (por ejemplo, un parámetro sin \
variación relevante), dilo brevemente en vez de omitir la sección.
"""


def generate_analysis(
    statement: str,
    module_type: str,
    params: dict[str, Any],
    solution: dict[str, Any],
    sensitivity: dict[str, Any],
) -> str:
    """
    Llama a Gemini UNA vez (sin tools) para redactar el análisis
    estructurado. Requiere GEMINI_API_KEY configurada; si no está,
    propaga el error (ver app/ai/client.py) para que la ruta lo maneje.
    """
    structure = "\n".join(MODULE_STRUCTURE.get(module_type, MODULE_STRUCTURE["lp"]))
    system = SYSTEM_TEMPLATE.format(
        module_label=MODULE_LABELS.get(module_type, module_type),
        statement=statement,
        params=json.dumps(params, ensure_ascii=False, indent=2),
        solution=json.dumps(solution, ensure_ascii=False, indent=2),
        sensitivity=json.dumps(sensitivity, ensure_ascii=False, indent=2),
        structure=structure,
    )

    response = generate_content(
        system_instruction=system,
        contents=[{"role": "user", "parts": [{"text": "Genera el análisis siguiendo la estructura indicada."}]}],
        max_output_tokens=2000,
    )

    candidates = response.get("candidates") or []
    if not candidates:
        return ""

    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts)
    return text.strip()
