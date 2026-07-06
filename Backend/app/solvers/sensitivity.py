"""
Análisis de sensibilidad GENÉRICO y DETALLADO.

Para LP ya calculamos precios sombra exactos (vía duales de HiGHS, ver
lp_solver.py). Pero además —y para TODOS los módulos (transporte, redes,
ILP, dinámica, inventarios)— ofrecemos un análisis de sensibilidad por
PERTURBACIÓN PARAMÉTRICA: volvemos a resolver el problema real subiendo
y bajando cada parámetro clave un cierto % y medimos el impacto real en
la solución óptima completa (no solo en el valor objetivo).

Requerimiento #6 ("Mejorar completamente el análisis de sensibilidad"):
para cada parámetro modificado se debe poder mostrar, con datos REALES:
  - parámetro original / modificado / % de cambio
  - variables afectadas (comparando valores antes vs. después)
  - restricciones afectadas (binding antes/después, si cambia)
  - solución anterior vs. nueva solución completa
  - si cambió la variable que entra/sale de la base
  - si cambió la factibilidad (el solver pasó de óptimo a infactible o viceversa)
  - si cambió la base óptima (qué variables eran > 0 antes y cuáles ahora)

`solve_fn` es cualquier función solve_xxx(model) -> dict con al menos
la llave "objective_value" (o la que se indique en `objective_key`) y,
cuando aplique, una llave "variables" (lista de {"name","value",...}).
"""
from __future__ import annotations

from typing import Any, Callable
import copy


def _get_by_path(obj: dict, path: str):
    parts = path.split(".")
    cur = obj
    for p in parts:
        cur = cur[int(p)] if p.isdigit() else cur[p]
    return cur


def _set_by_path(obj: dict, path: str, value):
    parts = path.split(".")
    cur = obj
    for p in parts[:-1]:
        cur = cur[int(p)] if p.isdigit() else cur[p]
    last = parts[-1]
    if last.isdigit():
        cur[int(last)] = value
    else:
        cur[last] = value


def _extract_variable_values(result: dict[str, Any]) -> dict[str, float]:
    """Normaliza distintas formas de reportar variables (LP/ILP usan
    result['variables'] = [{"name","value"},...]; otros módulos no
    siempre tienen variables con nombre, en cuyo caso se devuelve {})."""
    variables = result.get("variables")
    if not isinstance(variables, list):
        return {}
    out = {}
    for v in variables:
        if isinstance(v, dict) and "name" in v and "value" in v:
            try:
                out[v["name"]] = float(v["value"])
            except (TypeError, ValueError):
                continue
    return out


def _basis_set(variable_values: dict[str, float], tol: float = 1e-6) -> set[str]:
    """Variables "en la base" = con valor estrictamente positivo."""
    return {name for name, value in variable_values.items() if abs(value) > tol}


def _binding_map(result: dict[str, Any]) -> dict[str, bool]:
    constraints = result.get("constraints")
    if not isinstance(constraints, list):
        return {}
    out = {}
    for i, c in enumerate(constraints):
        if isinstance(c, dict) and "binding" in c:
            key = c.get("name") or f"restricción {i + 1}"
            out[key] = bool(c["binding"])
    return out


def _compare_solutions(base_result: dict[str, Any], new_result: dict[str, Any], objective_key: str) -> dict[str, Any]:
    base_status = base_result.get("status", "optimal")
    new_status = new_result.get("status", "optimal")
    base_feasible = base_status in ("optimal",)
    new_feasible = new_status in ("optimal",)

    base_vars = _extract_variable_values(base_result)
    new_vars = _extract_variable_values(new_result)

    all_names = sorted(set(base_vars) | set(new_vars))
    variables_diff = []
    for name in all_names:
        old_v = base_vars.get(name, 0.0)
        new_v = new_vars.get(name, 0.0)
        changed = abs(old_v - new_v) > 1e-6
        variables_diff.append({
            "variable": name,
            "old_value": round(old_v, 6),
            "new_value": round(new_v, 6),
            "changed": changed,
        })

    base_basis = _basis_set(base_vars)
    new_basis = _basis_set(new_vars)
    entering = sorted(new_basis - base_basis)   # variables que ERAN 0 y ahora son > 0
    leaving = sorted(base_basis - new_basis)    # variables que ERAN > 0 y ahora son 0
    basis_changed = bool(entering or leaving)

    base_binding = _binding_map(base_result)
    new_binding = _binding_map(new_result)
    constraints_diff = []
    for name in sorted(set(base_binding) | set(new_binding)):
        old_b = base_binding.get(name)
        new_b = new_binding.get(name)
        if old_b != new_b:
            constraints_diff.append({
                "constraint": name,
                "was_binding": old_b,
                "is_binding_now": new_b,
            })

    base_obj = base_result.get(objective_key)
    new_obj = new_result.get(objective_key)

    return {
        "feasibility_changed": base_feasible != new_feasible,
        "was_feasible": base_feasible,
        "is_feasible_now": new_feasible,
        "basis_changed": basis_changed,
        "entering_variables": entering,
        "leaving_variables": leaving,
        "variables_comparison": variables_diff,
        "constraints_binding_changes": constraints_diff,
        "old_objective_value": base_obj,
        "new_objective_value": new_obj,
    }


def parametric_sensitivity(
    model: dict[str, Any],
    solve_fn: Callable[[dict], dict],
    param_paths: list[str],
    deltas: tuple[float, ...] = (-0.20, -0.10, 0.10, 0.20),
    objective_key: str = "objective_value",
) -> dict[str, Any]:
    """
    param_paths: lista de "rutas" dentro del modelo a perturbar, p.ej.
        ["objective.coefficients.x1", "constraints.0.rhs", "D"]
    deltas: variaciones porcentuales a probar (-20%, -10%, +10%, +20%)

    Devuelve, por cada parámetro, un análisis DETALLADO ante cada
    variación: no solo el nuevo valor del objetivo, sino también qué
    variables cambiaron, si entró/salió alguna de la base, si cambió la
    factibilidad, y qué restricciones pasaron de activas a inactivas
    (o viceversa) — todo calculado resolviendo el modelo real de nuevo,
    nunca estimado.
    """
    base_result = solve_fn(model)
    base_value = base_result.get(objective_key)

    report = {"base_objective_value": base_value, "base_solution": base_result, "parameters": []}

    for path in param_paths:
        try:
            original = _get_by_path(model, path)
        except (KeyError, IndexError, TypeError):
            continue
        if not isinstance(original, (int, float)) or original == 0:
            continue

        points = []
        for d in deltas:
            new_val = original * (1 + d)
            perturbed = copy.deepcopy(model)
            _set_by_path(perturbed, path, new_val)
            try:
                result = solve_fn(perturbed)
                new_obj = result.get(objective_key)
                pct_change_obj = (
                    ((new_obj - base_value) / base_value) * 100
                    if base_value else None
                )
                comparison = _compare_solutions(base_result, result, objective_key)
            except Exception as exc:  # noqa: BLE001
                new_obj, pct_change_obj = None, None
                comparison = {"error": str(exc)}

            points.append({
                "delta_pct": round(d * 100, 1),
                "original_param_value": round(original, 6),
                "new_param_value": round(new_val, 4),
                "change_reason": f"Se perturbó el parámetro un {round(d * 100, 1)}% para medir su impacto real en la solución (recalculando con el solver).",
                "new_objective_value": round(new_obj, 4) if new_obj is not None else None,
                "objective_change_pct": round(pct_change_obj, 2) if pct_change_obj is not None else None,
                "comparison": comparison,
            })

        # elasticidad aprox = (%cambio objetivo) / (%cambio parámetro), usando el punto +10%
        ten_pct_point = next((p for p in points if p["delta_pct"] == 10.0), None)
        elasticity = None
        if ten_pct_point and ten_pct_point["objective_change_pct"] is not None:
            elasticity = round(ten_pct_point["objective_change_pct"] / 10.0, 3)

        # ¿algún punto de este parámetro cambió la base óptima o la factibilidad?
        any_basis_change = any(p["comparison"].get("basis_changed") for p in points if "comparison" in p)
        any_feasibility_change = any(p["comparison"].get("feasibility_changed") for p in points if "comparison" in p)

        report["parameters"].append({
            "path": path,
            "original_value": original,
            "elasticity_approx": elasticity,
            "critical": any_basis_change or any_feasibility_change,
            "basis_changes_in_range": any_basis_change,
            "feasibility_changes_in_range": any_feasibility_change,
            "points": points,
        })

    # Ordenamos por sensibilidad descendente para resaltar qué parámetros importan más;
    # los que cambian de base o factibilidad se consideran automáticamente los más críticos.
    report["parameters"].sort(
        key=lambda p: (
            1 if p["critical"] else 0,
            abs(p["elasticity_approx"]) if p["elasticity_approx"] is not None else -1,
        ),
        reverse=True,
    )
    return report
