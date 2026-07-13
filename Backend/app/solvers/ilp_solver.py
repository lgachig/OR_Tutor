"""
Solver de Programación Lineal Entera (ILP) usando PuLP + CBC
(CBC trae su propio Branch & Bound, no requiere licencias externas).

JSON de entrada: mismo formato que LP, pero cada variable declara su
"var_type": "continuous" | "integer" | "binary" en model["var_types"].

{
  "variables": ["x1","x2","y1"],
  "var_types": {"x1":"integer", "x2":"integer", "y1":"binary"},
  "objective": {"sense":"max", "coefficients": {...}},
  "constraints": [...]
}

También devolvemos la relajación LP (mismo modelo sin integralidad)
para poder mostrar la brecha de optimalidad (gap), tal como en el
módulo ILP del frontend.
"""
from __future__ import annotations

from typing import Any

import pulp

from app.solvers.lp_solver import solve_lp
from app.solvers.branch_and_bound_trace import branch_and_bound_trace


def _var_kind(t: str):
    return {
        "integer": pulp.LpInteger,
        "binary": pulp.LpBinary,
        "continuous": pulp.LpContinuous,
    }.get(t, pulp.LpContinuous)


def solve_ilp(model: dict[str, Any]) -> dict[str, Any]:
    variables = model["variables"]
    var_types = model.get("var_types", {})
    sense = model["objective"]["sense"].lower()
    obj_coef = model["objective"]["coefficients"]

    prob = pulp.LpProblem("ilp_model", pulp.LpMaximize if sense == "max" else pulp.LpMinimize)

    pulp_vars = {}
    for v in variables:
        vtype = var_types.get(v, "continuous")
        low = 0
        up = 1 if vtype == "binary" else None
        pulp_vars[v] = pulp.LpVariable(v, lowBound=low, upBound=up, cat=_var_kind(vtype))

    prob += pulp.lpSum(obj_coef.get(v, 0) * pulp_vars[v] for v in variables)

    for cons in model["constraints"]:
        for v in cons["coefficients"]:
            if v not in pulp_vars:
                raise ValueError(
                    f"La IA usó la variable '{v}' en la restricción "
                    f"'{cons.get('name', '(sin nombre)')}', pero no está en la lista "
                    f"de variables del modelo {variables}. Intenta reformular el enunciado."
                )
        expr = pulp.lpSum(coef * pulp_vars[v] for v, coef in cons["coefficients"].items())
        relation = cons["relation"]
        rhs = cons["rhs"]
        if relation == "<=":
            prob += expr <= rhs, cons.get("name")
        elif relation == ">=":
            prob += expr >= rhs, cons.get("name")
        elif relation == "=":
            prob += expr == rhs, cons.get("name")

    status = prob.solve(pulp.PULP_CBC_CMD(msg=False))
    status_str = pulp.LpStatus[status]

    if status_str != "Optimal":
        return {"status": status_str.lower(), "message": f"Estado del solver: {status_str}"}

    variables_out = [
        {"name": v, "label": model.get("var_labels", {}).get(v, v),
         "value": round(pulp_vars[v].value(), 6), "type": var_types.get(v, "continuous")}
        for v in variables
    ]

    # Relajación LP (mismo modelo, sin integralidad) para comparar y calcular el gap
    relaxation_model = {
        "variables": variables,
        "var_labels": model.get("var_labels", {}),
        "objective": model["objective"],
        "constraints": model["constraints"],
    }
    relaxation = solve_lp(relaxation_model)

    z_int = float(prob.objective.value())
    z_relax = relaxation.get("objective_value")
    gap_pct = None
    if z_relax not in (None, 0):
        gap_pct = round(abs((z_relax - z_int) / z_relax) * 100, 3)

    # Traza real del árbol de Branch & Bound (requerimiento #7), usando un
    # B&B propio sobre relajaciones LP reales. Se valida contra el óptimo
    # de CBC: si por límite de nodos no coincide, se marca explícitamente
    # en vez de mostrar un árbol inconsistente con la respuesta final.
    try:
        bnb = branch_and_bound_trace(model)
        bnb["matches_cbc"] = (
            bnb.get("incumbent_objective_value") is not None
            and abs(bnb["incumbent_objective_value"] - round(z_int, 6)) < 1e-4
        )
    except Exception as exc:  # noqa: BLE001
        bnb = {"error": str(exc), "matches_cbc": False}

    return {
        "status": "optimal",
        "objective_sense": sense,
        "objective_value": round(z_int, 6),
        "variables": variables_out,
        "lp_relaxation": {
            "objective_value": z_relax,
            "variables": relaxation.get("variables"),
        },
        "optimality_gap_pct": gap_pct,
        "branch_and_bound": bnb,
    }