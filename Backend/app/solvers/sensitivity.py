"""
Análisis de sensibilidad GENÉRICO.

Para LP ya calculamos precios sombra exactos (vía duales de HiGHS, ver
lp_solver.py). Pero además —y para TODOS los módulos (transporte, redes,
ILP, dinámica, inventarios)— ofrecemos un análisis de sensibilidad por
PERTURBACIÓN PARAMÉTRICA: volvemos a resolver el problema real subiendo
y bajando cada parámetro clave un cierto % y medimos el impacto en la
solución óptima. Esto es simple, robusto, funciona igual para cualquier
tipo de problema, y es pedagógicamente muy claro: "si D sube 10%, Q* sube
X%; si el costo de A sube 20%, la solución óptima cambia a...".

`solve_fn` es cualquier función solve_xxx(model) -> dict con al menos
la llave "objective_value" (o la que se indique en `objective_key`).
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

    Devuelve, por cada parámetro, cómo cambia el valor óptimo del
    objetivo ante cada variación — y el "% de sensibilidad" (elasticidad
    aproximada) para que el estudiante entienda qué parámetros son
    críticos y cuáles no.
    """
    base_result = solve_fn(model)
    base_value = base_result.get(objective_key)

    report = {"base_objective_value": base_value, "parameters": []}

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
            except Exception as exc:  # noqa: BLE001
                new_obj, pct_change_obj = None, None

            points.append({
                "delta_pct": round(d * 100, 1),
                "new_param_value": round(new_val, 4),
                "new_objective_value": round(new_obj, 4) if new_obj is not None else None,
                "objective_change_pct": round(pct_change_obj, 2) if pct_change_obj is not None else None,
            })

        # elasticidad aprox = (%cambio objetivo) / (%cambio parámetro), usando el punto +10%
        ten_pct_point = next((p for p in points if p["delta_pct"] == 10.0), None)
        elasticity = None
        if ten_pct_point and ten_pct_point["objective_change_pct"] is not None:
            elasticity = round(ten_pct_point["objective_change_pct"] / 10.0, 3)

        report["parameters"].append({
            "path": path,
            "original_value": original,
            "elasticity_approx": elasticity,
            "points": points,
        })

    # Ordenamos por sensibilidad descendente para resaltar qué parámetros importan más
    report["parameters"].sort(
        key=lambda p: abs(p["elasticity_approx"]) if p["elasticity_approx"] is not None else -1,
        reverse=True,
    )
    return report
