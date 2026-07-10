"""
Solver de Programación Dinámica.

Cubre el caso clásico de curso (el mismo que se ve en el módulo del
frontend): ASIGNACIÓN DE RECURSOS EN N ETAPAS — repartir M unidades de
un recurso entre N actividades/etapas para maximizar (o minimizar) el
retorno total, donde cada etapa tiene su propia función de retorno
r_t(unidades_asignadas).

JSON de entrada esperado:
{
  "sense": "max",
  "num_stages": 4,
  "resource_units": 5,
  # return_table[t][u] = retorno de asignar u unidades a la etapa t (t=0..N-1, u=0..M)
  "return_table": [
     [0,1,2,2,2,2],
     [0,2,3,4,4,4],
     [0,2,4,5,6,6],
     [0,1,3,5,6,7]
  ]
}

Se resuelve con recursión hacia atrás (backward induction), construyendo
la tabla f*_t(s) tal como se enseña en el curso, y se traza la política
óptima.
"""
from __future__ import annotations

from typing import Any
from app.solvers.dynamic_trace import generate_dynamic_trace


def solve_dynamic(model: dict[str, Any]) -> dict[str, Any]:
    sense = model.get("sense", "max").lower()
    n = model["num_stages"]
    m = model["resource_units"]
    r = model["return_table"]  # r[t][u]

    better = (lambda a, b: a > b) if sense == "max" else (lambda a, b: a < b)
    worst = float("-inf") if sense == "max" else float("inf")

    # f[t][s] = mejor retorno acumulado desde la etapa t hasta el final, con s unidades disponibles
    # decision[t][s] = unidades óptimas asignadas en la etapa t
    f = [[0.0] * (m + 1) for _ in range(n + 1)]
    decision = [[0] * (m + 1) for _ in range(n)]

    for t in range(n - 1, -1, -1):
        for s in range(m + 1):
            best_val = worst
            best_u = 0
            for u in range(0, s + 1):
                ret = r[t][u] if u < len(r[t]) else worst
                candidate = ret + f[t + 1][s - u]
                if better(candidate, best_val):
                    best_val = candidate
                    best_u = u
            f[t][s] = best_val
            decision[t][s] = best_u

    # Traza hacia adelante de la política óptima, empezando con todo el recurso disponible
    policy = []
    remaining = m
    for t in range(n):
        u = decision[t][remaining]
        policy.append({"stage": t + 1, "units_assigned": u, "remaining_before": remaining})
        remaining -= u

    trace = generate_dynamic_trace(model, f, decision, policy)

    # Variables normalizadas para que parametric_sensitivity detecte cambios en la política d*
    variables = [
        {
            "name": f"d_{step['stage']}",
            "value": step["units_assigned"],
            "label": f"Asignación Etapa {step['stage']} (estado s={step['remaining_before']})",
        }
        for step in policy
    ]

    return {
        "status": "optimal",
        "objective_sense": sense,
        "objective_value": round(f[0][m], 6),
        "dp_table": f,          # f[t][s] -> f*_{t+1}(s) en notación 1-indexada del curso
        "decision_table": decision,
        "optimal_policy": policy,
        "num_stages": n,
        "resource_units": m,
        "variables": variables,
        "procedure": trace,
        "procedures": trace,
    }

