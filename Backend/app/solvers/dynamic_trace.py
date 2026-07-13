"""
Trazas REALES y detalladas del solucionador de Programación Dinámica:

1. Inducción hacia atrás (Backward Induction):
   Documenta el cálculo recursivo desde la etapa N hasta la etapa 1 para cada
   estado s disponible (0..M). Por cada celda (t, s) se registran todas las
   evaluaciones candidatas d = u in [0, s] con su retorno inmediato r_t(u),
   el estado futuro s - u, el retorno óptimo acumulado f*_{t+1}(s - u) y el
   total r_t(u) + f*_{t+1}(s - u), indicando cuál fue la decisión óptima d*_t(s).

2. Trazado hacia adelante (Forward Trace):
   Reconstruye paso a paso la política óptima desde s_1 = M unidades hasta
   el final de las N etapas, mostrando la asignación d*_t(s_t), el retorno
   inmediato de esa etapa y el recurso restante s_{t+1} = s_t - d*_t(s_t).
"""
from __future__ import annotations

from typing import Any


def generate_dynamic_trace(
    model: dict[str, Any],
    f: list[list[float]],
    decision: list[list[int]],
    policy: list[dict[str, Any]],
) -> dict[str, Any]:
    sense = model.get("sense", "max").lower()
    n = model["num_stages"]
    m = model["resource_units"]
    r = model["return_table"]

    better = (lambda a, b: a > b) if sense == "max" else (lambda a, b: a < b)
    worst = float("-inf") if sense == "max" else float("inf")

    stages_trace = []
    # Recorremos desde N down to 1 (en notación 0-indexed: n-1 down to 0)
    for t in range(n - 1, -1, -1):
        stage_num = t + 1
        states_evals = []
        for s in range(m + 1):
            evaluations = []
            best_val = worst
            best_u = decision[t][s]
            for u in range(0, s + 1):
                ret = r[t][u] if u < len(r[t]) else worst
                fut_ret = f[t + 1][s - u]
                candidate = ret + fut_ret
                if better(candidate, best_val):
                    best_val = candidate
                evaluations.append({
                    "units_candidate": u,
                    "immediate_return": round(ret, 6) if ret != worst else None,
                    "future_state": s - u,
                    "future_return": round(fut_ret, 6),
                    "total_return": round(candidate, 6) if ret != worst else None,
                    "is_optimal": (u == best_u and abs(candidate - f[t][s]) < 1e-6),
                })

            op_str = "MAX" if sense == "max" else "MIN"
            formula_summary = (
                f"f*_{stage_num}({s}) = {op_str} {{ r_{stage_num}(u) + f*_{stage_num+1}({s}-u) }} = "
                f"{round(f[t][s], 6)} (con d* = {best_u})"
            )

            states_evals.append({
                "state": s,
                "optimal_return": round(f[t][s], 6),
                "optimal_decision": best_u,
                "evaluations": evaluations,
                "formula_summary": formula_summary,
            })

        stages_trace.append({
            "stage": stage_num,
            "stage_label": f"Etapa {stage_num}",
            "description": f"Evaluación de la Etapa {stage_num} desde estado s=0 hasta s={m}",
            "states": states_evals,
        })

    forward_steps = []
    remaining = m
    total_opt = 0.0
    for t in range(n):
        stage_num = t + 1
        u = decision[t][remaining]
        ret = r[t][u] if u < len(r[t]) else 0.0
        total_opt += ret
        next_rem = remaining - u
        forward_steps.append({
            "stage": stage_num,
            "stage_label": f"Etapa {stage_num}",
            "state_before": remaining,
            "decision_units": u,
            "immediate_return": round(ret, 6),
            "state_after": next_rem,
            "explanation": (
                f"En la Etapa {stage_num}, con {remaining} unidades disponibles (s={remaining}), "
                f"la decisión óptima según la tabla es d*_{stage_num}({remaining}) = {u} unidades. "
                f"Esto aporta un retorno de {round(ret, 6)} y deja {next_rem} unidades para la siguiente etapa."
            ),
        })
        remaining = next_rem

    return {
        "method": "backward_induction",
        "name": "Inducción Hacia Atrás y Política Óptima",
        "description": (
            "Cálculo recursivo exacto de Programación Dinámica en etapas, construyendo "
            "la tabla f*_t(s) mediante inducción hacia atrás y determinando la trayectoria de "
            "asignaciones óptimas."
        ),
        "objective_sense": sense,
        "num_stages": n,
        "resource_units": m,
        "stages_trace": stages_trace,
        "forward_trace": {
            "initial_units": m,
            "steps": forward_steps,
            "total_objective_value": round(total_opt, 6),
        },
    }