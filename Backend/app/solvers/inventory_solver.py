"""
Solver de Inventarios: EOQ básico, EOQ con faltantes planeados (backorders),
EOQ con descuentos por cantidad, EPQ (lote de producción económico), y
punto de reorden.

JSON de entrada esperado (según "subtype"):
{
  "subtype": "eoq_basic" | "eoq_backorders" | "eoq_discounts" | "epq" | "reorder_point",
  "D": 1200,      # demanda anual
  "S": 150,       # costo de ordenar por pedido
  "H": 8,         # costo de mantener 1 unidad/año
  "C": 25,        # precio unitario (opcional)
  "L": 0.5,       # lead time en meses (para reorder_point)
  "B": 10,        # costo de faltante por unidad/año (para backorders)
  "p": 4000,      # tasa de producción anual (para epq)
  "price_breaks": [{"min_qty":0,"price":25}, {"min_qty":300,"price":23}, ...]  # para descuentos
}
"""
from __future__ import annotations

import math
from typing import Any


def solve_inventory(model: dict[str, Any]) -> dict[str, Any]:
    subtype = model.get("subtype", "eoq_basic")
    handlers = {
        "eoq_basic": _eoq_basic,
        "eoq_backorders": _eoq_backorders,
        "eoq_discounts": _eoq_discounts,
        "epq": _epq,
        "reorder_point": _reorder_point,
    }
    handler = handlers.get(subtype)
    if not handler:
        return {"status": "error", "message": f"Subtipo de inventario no soportado: {subtype}"}
    return handler(model)


def _eoq_basic(model: dict[str, Any]) -> dict[str, Any]:
    D, S, H = model["D"], model["S"], model["H"]
    Q = math.sqrt((2 * D * S) / H)
    TC = (D / Q) * S + (Q / 2) * H
    N = D / Q
    T_months = (Q / D) * 12
    calculation_steps = [
        {
            "label": "Cantidad económica de pedido (Q*)",
            "formula": "Q* = √(2·D·S / H)",
            "substitution": f"Q* = √(2·{D}·{S} / {H})",
            "result": f"Q* = √({round(2*D*S,4)} / {H}) = √{round((2*D*S)/H,4)} = {round(Q, 4)}",
        },
        {
            "label": "Número de pedidos por año (N)",
            "formula": "N = D / Q*",
            "substitution": f"N = {D} / {round(Q, 4)}",
            "result": f"N = {round(N, 4)} pedidos/año",
        },
        {
            "label": "Costo total anual (TC)",
            "formula": "TC = (D/Q*)·S + (Q*/2)·H",
            "substitution": f"TC = ({D}/{round(Q,4)})·{S} + ({round(Q,4)}/2)·{H}",
            "result": f"TC = {round((D/Q)*S, 4)} + {round((Q/2)*H, 4)} = {round(TC, 4)}",
        },
    ]
    result = {
        "status": "optimal", "subtype": "eoq_basic",
        "Q_star": round(Q, 4), "objective_value": round(TC, 4), "total_cost": round(TC, 4),
        "orders_per_year": round(N, 4), "months_between_orders": round(T_months, 4),
        "calculation_steps": calculation_steps,
    }
    if "L" in model:
        extra = _reorder_point({**model, "D": D})
        result.update(extra["extra"])
        result["calculation_steps"] += extra.get("calculation_steps", [])
    return result


def _eoq_backorders(model: dict[str, Any]) -> dict[str, Any]:
    D, S, H, B = model["D"], model["S"], model["H"], model["B"]
    Q = math.sqrt((2 * D * S) / H) * math.sqrt((H + B) / B)
    max_shortage = Q * (H / (H + B))
    TC = math.sqrt(2 * D * S * H * (B / (H + B)))
    calculation_steps = [
        {
            "label": "Cantidad óptima de pedido con faltantes (Q*)",
            "formula": "Q* = √(2·D·S/H) · √((H+B)/B)",
            "substitution": f"Q* = √(2·{D}·{S}/{H}) · √(({H}+{B})/{B})",
            "result": f"Q* = {round(math.sqrt((2*D*S)/H), 4)} · {round(math.sqrt((H+B)/B), 4)} = {round(Q, 4)}",
        },
        {
            "label": "Faltante máximo planeado (S_max)",
            "formula": "S_max = Q* · H / (H+B)",
            "substitution": f"S_max = {round(Q,4)} · {H} / ({H}+{B})",
            "result": f"S_max = {round(max_shortage, 4)}",
        },
        {
            "label": "Costo total anual (TC)",
            "formula": "TC = √(2·D·S·H·B / (H+B))",
            "substitution": f"TC = √(2·{D}·{S}·{H}·{B} / ({H}+{B}))",
            "result": f"TC = {round(TC, 4)}",
        },
    ]
    return {
        "status": "optimal", "subtype": "eoq_backorders",
        "Q_star": round(Q, 4), "max_planned_shortage": round(max_shortage, 4),
        "objective_value": round(TC, 4), "total_cost": round(TC, 4),
        "calculation_steps": calculation_steps,
    }


def _epq(model: dict[str, Any]) -> dict[str, Any]:
    D, S, H, p = model["D"], model["S"], model["H"], model["p"]
    if p <= D:
        return {"status": "error", "message": "La tasa de producción p debe ser mayor que la demanda D"}
    Q = math.sqrt((2 * D * S) / (H * (1 - D / p)))
    max_inventory = Q * (1 - D / p)
    TC = (D / Q) * S + (max_inventory / 2) * H
    calculation_steps = [
        {
            "label": "Lote económico de producción (Q*)",
            "formula": "Q* = √(2·D·S / (H·(1 - D/p)))",
            "substitution": f"Q* = √(2·{D}·{S} / ({H}·(1 - {D}/{p})))",
            "result": f"Q* = √({round(2*D*S,4)} / {round(H*(1-D/p),6)}) = {round(Q, 4)}",
        },
        {
            "label": "Inventario máximo (I_max)",
            "formula": "I_max = Q* · (1 - D/p)",
            "substitution": f"I_max = {round(Q,4)} · (1 - {D}/{p})",
            "result": f"I_max = {round(max_inventory, 4)}",
        },
        {
            "label": "Costo total anual (TC)",
            "formula": "TC = (D/Q*)·S + (I_max/2)·H",
            "substitution": f"TC = ({D}/{round(Q,4)})·{S} + ({round(max_inventory,4)}/2)·{H}",
            "result": f"TC = {round(TC, 4)}",
        },
    ]
    return {
        "status": "optimal", "subtype": "epq",
        "Q_star": round(Q, 4), "max_inventory_level": round(max_inventory, 4),
        "objective_value": round(TC, 4), "total_cost": round(TC, 4),
        "calculation_steps": calculation_steps,
    }


def _eoq_discounts(model: dict[str, Any]) -> dict[str, Any]:
    D, S, H_rate_or_value = model["D"], model["S"], model["H"]
    breaks = sorted(model["price_breaks"], key=lambda b: b["min_qty"])
    # H puede ser un valor fijo o una tasa (% del precio); si viene "H_is_rate": true,
    # el costo de mantenimiento se recalcula por tramo como H_rate * precio_del_tramo
    h_is_rate = model.get("H_is_rate", False)

    candidates = []
    for i, br in enumerate(breaks):
        price = br["price"]
        H = H_rate_or_value * price if h_is_rate else H_rate_or_value
        Q = math.sqrt((2 * D * S) / H)
        lower = br["min_qty"]
        upper = breaks[i + 1]["min_qty"] if i + 1 < len(breaks) else float("inf")
        Q_feasible = min(max(Q, lower), upper - 1) if upper != float("inf") else max(Q, lower)
        # si el Q* teórico cae dentro del tramo, se usa; si no, se evalúa en el extremo del tramo
        Q_eval = Q if lower <= Q < upper else Q_feasible
        TC = (D / Q_eval) * S + (Q_eval / 2) * H + D * price
        candidates.append({
            "price_break_min_qty": lower, "unit_price": price,
            "Q_theoretical": round(Q, 4), "Q_used": round(Q_eval, 4),
            "H_used": round(H, 4), "total_cost": round(TC, 4),
        })

    best = min(candidates, key=lambda c: c["total_cost"])
    calculation_steps = [
        {
            "label": f"Tramo desde {c['price_break_min_qty']} unidades (precio {c['unit_price']})",
            "formula": "Q_teórico = √(2DS/H); si Q_teórico no cae en el tramo, se evalúa en el extremo del tramo",
            "substitution": f"Q_teórico = {c['Q_theoretical']}, Q_usado = {c['Q_used']}",
            "result": f"TC = (D/Q)·S + (Q/2)·H + D·precio = {c['total_cost']}",
        }
        for c in candidates
    ]
    return {
        "status": "optimal", "subtype": "eoq_discounts",
        "Q_star": best["Q_used"], "objective_value": best["total_cost"],
        "total_cost": best["total_cost"], "best_price_break": best,
        "all_candidates": candidates,
        "calculation_steps": calculation_steps,
    }


def _reorder_point(model: dict[str, Any]) -> dict[str, Any]:
    D, L = model["D"], model["L"]  # L en meses
    d_daily = D / 365
    R = d_daily * (L * 30)
    calculation_steps = [
        {
            "label": "Demanda diaria",
            "formula": "d = D / 365",
            "substitution": f"d = {D} / 365",
            "result": f"d = {round(d_daily, 4)} unidades/día",
        },
        {
            "label": "Punto de reorden (R)",
            "formula": "R = d · (L en días)",
            "substitution": f"R = {round(d_daily,4)} · ({L}·30)",
            "result": f"R = {round(d_daily,4)} · {round(L*30,4)} = {round(R, 4)}",
        },
    ]
    return {
        "status": "optimal", "subtype": "reorder_point",
        "reorder_point": round(R, 4), "objective_value": round(R, 4),
        "daily_demand": round(d_daily, 4),
        "extra": {"reorder_point": round(R, 4), "daily_demand": round(d_daily, 4)},
        "calculation_steps": calculation_steps,
    }
