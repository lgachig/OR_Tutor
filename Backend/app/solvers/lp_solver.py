"""
Solver de Programación Lineal.

Espera un JSON de este tipo (esto es exactamente lo que la IA debe
extraer del enunciado, ver app/ai/tools.py -> submit_lp_model):

{
  "variables": ["x1", "x2"],
  "var_labels": {"x1": "Unidades de A", "x2": "Unidades de B"},
  "objective": {"sense": "max", "coefficients": {"x1": 5, "x2": 4}},
  "constraints": [
    {"name": "Horas máquina", "coefficients": {"x1": 6, "x2": 4}, "relation": "<=", "rhs": 240},
    {"name": "Materia prima", "coefficients": {"x1": 4, "x2": 8}, "relation": "<=", "rhs": 500}
  ]
}

Usa scipy.optimize.linprog (método HiGHS) que resuelve el problema Y
devuelve directamente los precios sombra (duales) de cada restricción,
sin necesidad de instalar un solver externo tipo CPLEX/Gurobi.
"""
from __future__ import annotations

from typing import Any

import numpy as np
from scipy.optimize import linprog

from app.solvers.simplex_trace import build_all_procedures


def _build_matrices(model: dict[str, Any]):
    variables: list[str] = model["variables"]
    n = len(variables)
    idx = {v: i for i, v in enumerate(variables)}

    sense = model["objective"]["sense"].lower()
    obj_coef = model["objective"]["coefficients"]
    c = np.zeros(n)
    for v, coef in obj_coef.items():
        if v not in idx:
            raise ValueError(
                f"La IA usó la variable '{v}' en la función objetivo, pero no está "
                f"en la lista de variables del modelo {variables}. Intenta reformular "
                f"el enunciado o vuelve a intentarlo."
            )
        c[idx[v]] = coef
    # linprog SIEMPRE minimiza -> si es MAX, invertimos signo
    c_used = -c if sense == "max" else c

    A_ub, b_ub = [], []
    A_eq, b_eq = [], []
    constraint_meta = []  # guardamos a qué fila de A_ub/A_eq corresponde cada restricción

    for cons in model["constraints"]:
        row = np.zeros(n)
        for v, coef in cons["coefficients"].items():
            if v not in idx:
                raise ValueError(
                    f"La IA usó la variable '{v}' en la restricción "
                    f"'{cons.get('name', '(sin nombre)')}', pero no está en la lista "
                    f"de variables del modelo {variables}. Intenta reformular el enunciado."
                )
            row[idx[v]] = coef
        relation = cons["relation"]
        rhs = float(cons["rhs"])

        if relation == "<=":
            A_ub.append(row)
            b_ub.append(rhs)
            constraint_meta.append({"kind": "ub", "row": len(A_ub) - 1, **cons})
        elif relation == ">=":
            A_ub.append(-row)
            b_ub.append(-rhs)
            constraint_meta.append({"kind": "ub", "row": len(A_ub) - 1, **cons})
        elif relation == "=":
            A_eq.append(row)
            b_eq.append(rhs)
            constraint_meta.append({"kind": "eq", "row": len(A_eq) - 1, **cons})
        else:
            raise ValueError(f"Relación de restricción no soportada: {relation}")

    bounds = [(0, None) for _ in range(n)]  # no negatividad por defecto

    return {
        "variables": variables,
        "idx": idx,
        "sense": sense,
        "c": c,
        "c_used": c_used,
        "A_ub": np.array(A_ub) if A_ub else None,
        "b_ub": np.array(b_ub) if b_ub else None,
        "A_eq": np.array(A_eq) if A_eq else None,
        "b_eq": np.array(b_eq) if b_eq else None,
        "bounds": bounds,
        "constraint_meta": constraint_meta,
    }


def solve_lp(model: dict[str, Any]) -> dict[str, Any]:
    built = _build_matrices(model)

    res = linprog(
        c=built["c_used"],
        A_ub=built["A_ub"],
        b_ub=built["b_ub"],
        A_eq=built["A_eq"],
        b_eq=built["b_eq"],
        bounds=built["bounds"],
        method="highs",
    )

    if not res.success:
        return {"status": "infeasible_or_error", "message": res.message}

    sense = built["sense"]
    z = res.fun if sense == "min" else -res.fun

    variables_out = []
    for v in built["variables"]:
        i = built["idx"][v]
        variables_out.append({
            "name": v,
            "label": model.get("var_labels", {}).get(v, v),
            "value": round(float(res.x[i]), 6),
        })

    # --- Precios sombra (duales) y holguras, directo de HiGHS ---
    constraints_out = []
    ub_marginals = res.ineqlin.marginals if built["A_ub"] is not None else []
    eq_marginals = res.eqlin.marginals if built["A_eq"] is not None else []
    ub_slack = res.ineqlin.residual if built["A_ub"] is not None else []

    for cons in built["constraint_meta"]:
        if cons["kind"] == "ub":
            dual = float(ub_marginals[cons["row"]])
            slack = float(ub_slack[cons["row"]])
            # si la restricción original era >=, invertimos signo de dual/slack para que
            # tengan el sentido intuitivo del enunciado original
            if cons["relation"] == ">=":
                dual = -dual
                slack = -slack
        else:
            dual = float(eq_marginals[cons["row"]])
            slack = 0.0

        # el dual de linprog está en términos de "minimizar c_used";
        # si el problema original era MAX, el precio sombra real tiene signo opuesto
        real_dual = dual if sense == "min" else -dual

        constraints_out.append({
            "name": cons.get("name", ""),
            "expression": cons["coefficients"],
            "relation": cons["relation"],
            "rhs": cons["rhs"],
            "shadow_price": round(real_dual, 6),
            "slack": round(slack, 6),
            "binding": abs(slack) < 1e-6,
        })

    # Trazas reales de cada método seleccionable en el frontend (Gráfico,
    # Simplex, Gran M, Dos Fases, Software). Todas resuelven el MISMO
    # modelo; solo cambia el procedimiento mostrado (requerimiento: al
    # cambiar el método debe cambiar el procedimiento/tablas mostradas).
    try:
        procedures = build_all_procedures(model)
    except Exception:  # noqa: BLE001
        procedures = None

    return {
        "status": "optimal",
        "objective_sense": sense,
        "objective_value": round(float(z), 6),
        "variables": variables_out,
        "constraints": constraints_out,
        "procedures": procedures,
    }


def resolve_with_overrides(model: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    """
    Vuelve a resolver el mismo modelo pero con algunos valores cambiados.
    `overrides` puede traer, p.ej.:
      {"objective.coefficients.x1": 8}
      {"constraints.0.rhs": 300}
    Se usa desde el chat para responder preguntas tipo "¿y si x1 vale 8?"
    con un cálculo real, no una suposición del modelo de lenguaje.
    """
    import copy
    new_model = copy.deepcopy(model)

    for path, value in overrides.items():
        parts = path.split(".")
        target = new_model
        for p in parts[:-1]:
            target = target[int(p)] if p.isdigit() else target[p]
        last = parts[-1]
        if last.isdigit():
            target[int(last)] = value
        else:
            target[last] = value

    return solve_lp(new_model)
