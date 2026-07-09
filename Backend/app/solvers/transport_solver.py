"""
Solver de problemas de Transporte.

JSON de entrada esperado:
{
  "origins": ["O1", "O2", "O3"],
  "destinations": ["D1", "D2", "D3", "D4"],
  "supply": [120, 80, 60],
  "demand": [90, 70, 50, 50],
  "costs": [[2,3,1,5],[7,4,3,2],[6,5,8,4]]
}

Internamente se modela como un LP clásico (min costo total sujeto a
oferta/demanda) y se resuelve con HiGHS. Si el problema está
desbalanceado, se agrega automáticamente un origen o destino ficticio
con costo 0 (igual que enseña la teoría clásica de transporte).
"""
from __future__ import annotations

from typing import Any

import numpy as np
from scipy.optimize import linprog

from app.solvers.transport_trace import build_transport_procedures


def solve_transport(model: dict[str, Any]) -> dict[str, Any]:
    origins = list(model["origins"])
    destinations = list(model["destinations"])
    supply = list(map(float, model["supply"]))
    demand = list(map(float, model["demand"]))
    costs = [list(map(float, row)) for row in model["costs"]]

    total_supply, total_demand = sum(supply), sum(demand)
    balance_note = None
    if abs(total_supply - total_demand) > 1e-6:
        if total_supply > total_demand:
            destinations = destinations + ["Destino ficticio"]
            demand = demand + [total_supply - total_demand]
            for row in costs:
                row.append(0.0)
            balance_note = f"Se agregó un destino ficticio con demanda {total_supply - total_demand:.2f} (costo 0) para balancear."
        else:
            origins = origins + ["Origen ficticio"]
            supply = supply + [total_demand - total_supply]
            costs.append([0.0] * len(destinations))
            balance_note = f"Se agregó un origen ficticio con oferta {total_demand - total_supply:.2f} (costo 0) para balancear."

    m, n = len(origins), len(destinations)
    c = np.array(costs).flatten()  # x_ij en orden fila-mayor

    # Restricciones de oferta: sum_j x_ij = supply_i
    A_eq, b_eq = [], []
    for i in range(m):
        row = np.zeros(m * n)
        row[i * n:(i + 1) * n] = 1
        A_eq.append(row)
        b_eq.append(supply[i])
    # Restricciones de demanda: sum_i x_ij = demand_j
    for j in range(n):
        row = np.zeros(m * n)
        for i in range(m):
            row[i * n + j] = 1
        A_eq.append(row)
        b_eq.append(demand[j])

    res = linprog(c=c, A_eq=np.array(A_eq), b_eq=np.array(b_eq),
                   bounds=[(0, None)] * (m * n), method="highs")

    if not res.success:
        return {"status": "infeasible_or_error", "message": res.message}

    x = res.x.reshape(m, n)
    allocation = []
    for i in range(m):
        for j in range(n):
            if x[i, j] > 1e-6:
                allocation.append({
                    "origin": origins[i],
                    "destination": destinations[j],
                    "units": round(float(x[i, j]), 4),
                    "unit_cost": costs[i][j],
                })

    try:
        procedures = build_transport_procedures(supply, demand, costs)
        procedures["MODI"]["matches_lp"] = (
            procedures["MODI"].get("final_total_cost") is not None
            and abs(procedures["MODI"]["final_total_cost"] - round(float(res.fun), 4)) < 1e-2
        )
        if "Stepping Stone" in procedures and not procedures["Stepping Stone"].get("error"):
            procedures["Stepping Stone"]["matches_lp"] = (
                procedures["Stepping Stone"].get("final_total_cost") is not None
                and abs(procedures["Stepping Stone"]["final_total_cost"] - round(float(res.fun), 4)) < 1e-2
            )
    except Exception as exc:  # noqa: BLE001
        procedures = {"error": str(exc)}

    return {
        "status": "optimal",
        "balance_note": balance_note,
        "objective_value": round(float(res.fun), 4),
        "total_cost": round(float(res.fun), 4),
        "allocation_matrix": x.round(4).tolist(),
        "allocation": allocation,
        "origins": origins,
        "destinations": destinations,
        "procedures": procedures,
    }
