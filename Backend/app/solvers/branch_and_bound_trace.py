"""
Traza REAL del árbol de Branch & Bound para problemas de Programación
Lineal Entera (requerimiento #7: "no generar tablas ficticias... cada
iteración debe visualizarse completamente").

PuLP/CBC (usado en ilp_solver.py para el resultado final, por ser
robusto y rápido) no expone su árbol de branch & bound interno de forma
sencilla. Este módulo implementa un Branch & Bound genérico propio,
usando el MISMO solver LP real (scipy/HiGHS vía app.solvers.lp_solver)
para resolver cada relajación del árbol, y registra cada nodo:

  - qué variable fraccionaria se ramificó,
  - las dos restricciones hijas (<= piso, >= techo),
  - el valor de la relajación en cada hijo,
  - si el nodo se podó (por cota, por infactibilidad, o por ya ser entero),
  - el mejor entero encontrado hasta ese momento (incumbente).

El resultado final (valor objetivo entero) se valida contra el que ya
calculó PuLP/CBC en ilp_solver.py; si no coinciden (por límite de nodos
o un caso numéricamente atípico), se marca `matches_cbc: False` en vez
de mostrar un árbol que no es coherente con la respuesta final.
"""
from __future__ import annotations

import copy
import math
from typing import Any

from app.solvers.lp_solver import solve_lp

_INT_TOL = 1e-6


def _is_integer(value: float) -> bool:
    return abs(value - round(value)) < _INT_TOL


def _add_bound_constraint(model: dict[str, Any], var: str, relation: str, rhs: float, tag: str) -> dict[str, Any]:
    new_model = copy.deepcopy(model)
    new_model.setdefault("constraints", []).append({
        "name": tag,
        "coefficients": {var: 1.0},
        "relation": relation,
        "rhs": rhs,
    })
    return new_model


def branch_and_bound_trace(model: dict[str, Any], max_nodes: int = 60) -> dict[str, Any]:
    variables = model["variables"]
    var_types = model.get("var_types", {})
    integer_vars = [v for v in variables if var_types.get(v, "continuous") in ("integer", "binary")]
    sense = model["objective"]["sense"].lower()

    # Modelo base para relajaciones: variables binarias necesitan x <= 1 explícito
    # (solve_lp solo asume x >= 0 por defecto).
    base_model = copy.deepcopy(model)
    for v in variables:
        if var_types.get(v) == "binary":
            base_model.setdefault("constraints", []).append({
                "name": f"{v} <= 1 (binaria)",
                "coefficients": {v: 1.0},
                "relation": "<=",
                "rhs": 1.0,
            })

    better = (lambda a, b: a > b + 1e-9) if sense == "max" else (lambda a, b: a < b - 1e-9)
    worst = float("-inf") if sense == "max" else float("inf")

    nodes: list[dict[str, Any]] = []
    incumbent = {"objective_value": None, "variables": None, "node_id": None}
    node_counter = {"n": 0}

    def solve_node(node_model: dict[str, Any], depth: int, parent_id: int | None, branch_desc: str) -> None:
        if node_counter["n"] >= max_nodes:
            return
        node_counter["n"] += 1
        node_id = node_counter["n"]

        try:
            relaxation = solve_lp(node_model)
        except Exception as exc:  # noqa: BLE001
            nodes.append({
                "node_id": node_id, "parent_id": parent_id, "depth": depth,
                "branch_description": branch_desc, "status": "error",
                "pruned": True, "prune_reason": f"Error al resolver la relajación: {exc}",
            })
            return

        if relaxation.get("status") != "optimal":
            nodes.append({
                "node_id": node_id, "parent_id": parent_id, "depth": depth,
                "branch_description": branch_desc, "status": "infeasible",
                "pruned": True, "prune_reason": "Relajación LP infactible: se poda la rama.",
            })
            return

        obj_value = relaxation["objective_value"]
        var_values = {v["name"]: v["value"] for v in relaxation["variables"]}

        # Poda por cota: si ya hay un incumbente y esta relajación no puede superarlo, se poda.
        if incumbent["objective_value"] is not None and not better(obj_value, incumbent["objective_value"]):
            nodes.append({
                "node_id": node_id, "parent_id": parent_id, "depth": depth,
                "branch_description": branch_desc, "status": "bounded",
                "relaxation_objective_value": obj_value, "relaxation_variables": var_values,
                "pruned": True,
                "prune_reason": f"Cota de la relajación ({round(obj_value, 4)}) no mejora al incumbente actual ({round(incumbent['objective_value'], 4)}): se poda.",
            })
            return

        fractional = [v for v in integer_vars if not _is_integer(var_values.get(v, 0.0))]

        if not fractional:
            # Solución entera factible: candidato a incumbente
            is_new_incumbent = incumbent["objective_value"] is None or better(obj_value, incumbent["objective_value"])
            if is_new_incumbent:
                incumbent["objective_value"] = obj_value
                incumbent["variables"] = var_values
                incumbent["node_id"] = node_id
            nodes.append({
                "node_id": node_id, "parent_id": parent_id, "depth": depth,
                "branch_description": branch_desc, "status": "integer_feasible",
                "relaxation_objective_value": obj_value, "relaxation_variables": var_values,
                "pruned": True,
                "prune_reason": "Todas las variables enteras/binarias ya son enteras en esta relajación: nodo entero factible.",
                "is_new_incumbent": is_new_incumbent,
            })
            return

        # Ramificar sobre la variable más fraccionaria (más cercana a 0.5 de distancia al entero)
        branch_var = max(fractional, key=lambda v: abs(var_values[v] - round(var_values[v])))
        frac_value = var_values[branch_var]
        floor_v = math.floor(frac_value)
        ceil_v = math.ceil(frac_value)

        nodes.append({
            "node_id": node_id, "parent_id": parent_id, "depth": depth,
            "branch_description": branch_desc, "status": "branched",
            "relaxation_objective_value": obj_value, "relaxation_variables": var_values,
            "pruned": False,
            "branch_variable": branch_var,
            "branch_variable_value": round(frac_value, 6),
            "child_left": f"{branch_var} <= {floor_v}",
            "child_right": f"{branch_var} >= {ceil_v}",
        })

        left_model = _add_bound_constraint(node_model, branch_var, "<=", float(floor_v), f"{branch_var} <= {floor_v}")
        solve_node(left_model, depth + 1, node_id, f"{branch_var} <= {floor_v}")

        right_model = _add_bound_constraint(node_model, branch_var, ">=", float(ceil_v), f"{branch_var} >= {ceil_v}")
        solve_node(right_model, depth + 1, node_id, f"{branch_var} >= {ceil_v}")

    solve_node(base_model, 0, None, "Nodo raíz (relajación LP sin integralidad)")

    return {
        "nodes": nodes,
        "total_nodes_explored": len(nodes),
        "incumbent_objective_value": round(incumbent["objective_value"], 6) if incumbent["objective_value"] is not None else None,
        "incumbent_variables": incumbent["variables"],
        "node_limit_reached": node_counter["n"] >= max_nodes,
        "note": (
            "Cada nodo resuelve una relajación LP real (scipy/HiGHS) con una restricción extra "
            "de acotamiento sobre la variable ramificada. Se poda un nodo cuando es infactible, "
            "cuando su cota ya no puede mejorar al mejor entero encontrado, o cuando su relajación "
            "ya es entera (candidato a incumbente)."
        ),
    }
