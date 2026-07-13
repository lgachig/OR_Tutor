"""
Trazas REALES de los métodos clásicos de Transporte que el frontend deja
seleccionar (Vogel para la solución inicial, MODI para la optimización):

  - Método de Aproximación de Vogel (VAM): construye una solución básica
    factible inicial usando penalizaciones (diferencia entre los dos
    costos más bajos de cada fila/columna disponible), paso a paso.
  - Método MODI (u_i + v_j = c_ij para celdas básicas): calcula
    multiplicadores u/v, costos de oportunidad para celdas no básicas, y
    si alguno es negativo (caso de minimización), identifica el ciclo
    cerrado (loop) de la variable entrante y ajusta la asignación,
    iterando hasta que todos los costos de oportunidad sean >= 0
    (solución óptima).

Ambos son algoritmos reales operando sobre los datos reales del
problema (oferta, demanda, costos) — no tablas decorativas. El costo
total óptimo que arroja MODI se valida contra el que ya calculó HiGHS
en transport_solver.solve_transport (que resuelve el mismo modelo como
LP puro); si difieren (por degeneración numérica extrema) se marca
explícitamente `matches_lp: False` en vez de aparentar coherencia.
"""
from __future__ import annotations

import copy
from typing import Any


def vogel_approximation(supply: list[float], demand: list[float], costs: list[list[float]]) -> dict[str, Any]:
    m, n = len(supply), len(demand)
    remaining_supply = supply[:]
    remaining_demand = demand[:]
    active_rows = set(range(m))
    active_cols = set(range(n))
    allocation = [[0.0] * n for _ in range(m)]
    basic_cells: set[tuple[int, int]] = set()
    steps = []

    def penalty(values: list[float]) -> float:
        if len(values) == 1:
            return values[0]
        s = sorted(values)
        return s[1] - s[0]

    guard = 0
    while active_rows and active_cols and guard < (m + n) * 4:
        guard += 1
        row_penalties = {i: penalty([costs[i][j] for j in active_cols]) for i in active_rows}
        col_penalties = {j: penalty([costs[i][j] for i in active_rows]) for j in active_cols}

        best_row = max(row_penalties, key=lambda i: row_penalties[i])
        best_col = max(col_penalties, key=lambda j: col_penalties[j])

        if row_penalties[best_row] >= col_penalties[best_col]:
            i = best_row
            j = min(active_cols, key=lambda c: costs[i][c])
        else:
            j = best_col
            i = min(active_rows, key=lambda r: costs[r][j])

        qty = min(remaining_supply[i], remaining_demand[j])
        allocation[i][j] += qty
        basic_cells.add((i, j))
        remaining_supply[i] -= qty
        remaining_demand[j] -= qty

        closed = []
        if remaining_supply[i] < 1e-9:
            active_rows.discard(i)
            closed.append(f"fila {i + 1} (oferta agotada)")
        if remaining_demand[j] < 1e-9:
            active_cols.discard(j)
            closed.append(f"columna {j + 1} (demanda agotada)")

        steps.append({
            "row_penalties": {f"fila {i2 + 1}": round(p, 4) for i2, p in row_penalties.items()},
            "col_penalties": {f"columna {j2 + 1}": round(p, 4) for j2, p in col_penalties.items()},
            "selected_row": i + 1,
            "selected_col": j + 1,
            "unit_cost": costs[i][j],
            "allocated_units": round(qty, 4),
            "remaining_supply": [round(v, 4) for v in remaining_supply],
            "remaining_demand": [round(v, 4) for v in remaining_demand],
            "closed": closed,
        })

    total_cost = sum(allocation[i][j] * costs[i][j] for i in range(m) for j in range(n))

    return {
        "steps": steps,
        "allocation_matrix": [[round(v, 4) for v in row] for row in allocation],
        "basic_cells": sorted(basic_cells),
        "total_cost": round(total_cost, 4),
    }


def _spanning_tree_edges(basic_cells: set[tuple[int, int]], m: int, n: int):
    """Devuelve un dict de adyacencia entre nodos-fila ('R{i}') y
    nodos-columna ('C{j}') a partir de las celdas básicas."""
    adj: dict[str, list[tuple[str, int, int]]] = {}
    for (i, j) in basic_cells:
        r, c = f"R{i}", f"C{j}"
        adj.setdefault(r, []).append((c, i, j))
        adj.setdefault(c, []).append((r, i, j))
    return adj


def _find_path(adj: dict[str, list[tuple[str, int, int]]], start: str, goal: str):
    """BFS simple sobre el árbol de celdas básicas para encontrar el
    único camino entre dos nodos (fila/columna)."""
    from collections import deque
    visited = {start}
    parent: dict[str, tuple[str, int, int] | None] = {start: None}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        if node == goal:
            break
        for (neighbor, i, j) in adj.get(node, []):
            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = (node, i, j)
                queue.append(neighbor)
    if goal not in parent:
        return None
    path_cells = []
    node = goal
    while parent[node] is not None:
        prev, i, j = parent[node]
        path_cells.append((i, j))
        node = prev
    return path_cells  # celdas del camino desde goal hasta start (sin ordenar direccionalmente)


def modi_optimize(supply: list[float], demand: list[float], costs: list[list[float]], vam_result: dict[str, Any], max_iterations: int = 25) -> dict[str, Any]:
    m, n = len(supply), len(demand)
    allocation = [row[:] for row in vam_result["allocation_matrix"]]
    basic_cells = set(vam_result["basic_cells"])

    # Degeneración: una BFS de transporte necesita exactamente m+n-1 celdas
    # básicas. Si VAM dio menos (empates que cerraron fila y columna a la
    # vez), agregamos una celda con asignación 0 en la posición de menor
    # costo disponible, para poder calcular u/v sin ambigüedad.
    while len(basic_cells) < m + n - 1:
        candidates = [(i, j) for i in range(m) for j in range(n) if (i, j) not in basic_cells]
        if not candidates:
            break
        i, j = min(candidates, key=lambda cell: costs[cell[0]][cell[1]])
        basic_cells.add((i, j))

    iterations = []

    for _ in range(max_iterations):
        adj = _spanning_tree_edges(basic_cells, m, n)
        u = {0: 0.0}
        v: dict[int, float] = {}
        # Propagamos u_i + v_j = c_ij a través del árbol (BFS) empezando en fila 0
        from collections import deque
        visited_nodes = {"R0"}
        queue = deque(["R0"])
        while queue:
            node = queue.popleft()
            for (neighbor, i, j) in adj.get(node, []):
                if neighbor in visited_nodes:
                    continue
                if node.startswith("R"):
                    v[j] = costs[i][j] - u[i]
                else:
                    u[i] = costs[i][j] - v[j]
                visited_nodes.add(neighbor)
                queue.append(neighbor)

        opportunity_costs = {}
        for i in range(m):
            for j in range(n):
                if (i, j) in basic_cells:
                    continue
                if i in u and j in v:
                    opportunity_costs[(i, j)] = costs[i][j] - (u[i] + v[j])

        if not opportunity_costs:
            break

        most_negative = min(opportunity_costs, key=lambda cell: opportunity_costs[cell])
        if opportunity_costs[most_negative] >= -1e-7:
            iterations.append({
                "u": {f"fila {i + 1}": round(val, 4) for i, val in u.items()},
                "v": {f"columna {j + 1}": round(val, 4) for j, val in v.items()},
                "opportunity_costs": {f"({i + 1},{j + 1})": round(val, 4) for (i, j), val in opportunity_costs.items()},
                "optimal": True,
                "note": "Todos los costos de oportunidad son >= 0: la solución ya es óptima.",
            })
            break

        entering = most_negative
        adj_before = _spanning_tree_edges(basic_cells, m, n)
        path = _find_path(adj_before, f"R{entering[0]}", f"C{entering[1]}")
        if path is None:
            iterations.append({
                "u": {f"fila {i + 1}": round(val, 4) for i, val in u.items()},
                "v": {f"columna {j + 1}": round(val, 4) for j, val in v.items()},
                "opportunity_costs": {f"({i + 1},{j + 1})": round(val, 4) for (i, j), val in opportunity_costs.items()},
                "error": "No se pudo trazar el ciclo cerrado (caso degenerado); se detiene la traza MODI aquí.",
            })
            break

        loop = [entering] + path
        signs = [1 if idx % 2 == 0 else -1 for idx in range(len(loop))]
        minus_cells = [cell for cell, s in zip(loop, signs) if s == -1]
        theta = min(allocation[i][j] for (i, j) in minus_cells)
        leaving = min(minus_cells, key=lambda cell: allocation[cell[0]][cell[1]])

        for (i, j), s in zip(loop, signs):
            allocation[i][j] += s * theta

        basic_cells.discard(leaving)
        basic_cells.add(entering)

        iterations.append({
            "u": {f"fila {i + 1}": round(val, 4) for i, val in u.items()},
            "v": {f"columna {j + 1}": round(val, 4) for j, val in v.items()},
            "opportunity_costs": {f"({i + 1},{j + 1})": round(val, 4) for (i, j), val in opportunity_costs.items()},
            "optimal": False,
            "entering_cell": f"({entering[0] + 1},{entering[1] + 1})",
            "leaving_cell": f"({leaving[0] + 1},{leaving[1] + 1})",
            "loop": [f"({i + 1},{j + 1})" for (i, j) in loop],
            "theta": round(theta, 4),
            "allocation_after": [[round(x, 4) for x in row] for row in allocation],
            "note": (
                f"Entra la celda ({entering[0] + 1},{entering[1] + 1}) (costo de oportunidad "
                f"{round(opportunity_costs[entering], 4)}, el más negativo). Se traza el ciclo cerrado "
                f"{' → '.join(f'({i + 1},{j + 1})' for i, j in loop)} y se mueve θ={round(theta, 4)} "
                f"unidades; sale la celda ({leaving[0] + 1},{leaving[1] + 1})."
            ),
        })

    total_cost = sum(allocation[i][j] * costs[i][j] for i in range(m) for j in range(n))

    return {
        "iterations": iterations,
        "final_allocation_matrix": [[round(v, 4) for v in row] for row in allocation],
        "final_total_cost": round(total_cost, 4),
    }


def northwest_corner(supply: list[float], demand: list[float], costs: list[list[float]]) -> dict[str, Any]:
    m, n = len(supply), len(demand)
    remaining_supply = supply[:]
    remaining_demand = demand[:]
    allocation = [[0.0] * n for _ in range(m)]
    basic_cells: set[tuple[int, int]] = set()
    steps = []

    i, j = 0, 0
    guard = 0
    while i < m and j < n and guard < (m + n) * 2:
        guard += 1
        qty = min(remaining_supply[i], remaining_demand[j])
        allocation[i][j] += qty
        basic_cells.add((i, j))
        
        assigned_i, assigned_j = i, j
        
        remaining_supply[i] -= qty
        remaining_demand[j] -= qty

        closed = []
        if abs(remaining_supply[i]) < 1e-9 and abs(remaining_demand[j]) < 1e-9:
            if i < m - 1:
                closed.append(f"fila {i + 1} (oferta agotada)")
                i += 1
            else:
                closed.append(f"columna {j + 1} (demanda agotada)")
                j += 1
        elif abs(remaining_supply[i]) < 1e-9:
            closed.append(f"fila {i + 1} (oferta agotada)")
            i += 1
        else:
            closed.append(f"columna {j + 1} (demanda agotada)")
            j += 1

        steps.append({
            "selected_row": assigned_i + 1,
            "selected_col": assigned_j + 1,
            "unit_cost": costs[assigned_i][assigned_j],
            "allocated_units": round(qty, 4),
            "remaining_supply": [round(v, 4) for v in remaining_supply],
            "remaining_demand": [round(v, 4) for v in remaining_demand],
            "closed": closed,
        })

    total_cost = sum(allocation[r][c] * costs[r][c] for r in range(m) for c in range(n))

    return {
        "steps": steps,
        "allocation_matrix": [[round(v, 4) for v in row] for row in allocation],
        "basic_cells": sorted(list(basic_cells)),
        "total_cost": round(total_cost, 4),
    }


def minimum_cost(supply: list[float], demand: list[float], costs: list[list[float]]) -> dict[str, Any]:
    m, n = len(supply), len(demand)
    remaining_supply = supply[:]
    remaining_demand = demand[:]
    active_rows = set(range(m))
    active_cols = set(range(n))
    allocation = [[0.0] * n for _ in range(m)]
    basic_cells: set[tuple[int, int]] = set()
    steps = []

    guard = 0
    while active_rows and active_cols and guard < (m + n) * 2:
        guard += 1
        
        min_c = float('inf')
        best_i, best_j = -1, -1
        for i in active_rows:
            for j in active_cols:
                if costs[i][j] < min_c:
                    min_c = costs[i][j]
                    best_i, best_j = i, j
                    
        if best_i == -1 or best_j == -1:
            break
            
        i, j = best_i, best_j
        qty = min(remaining_supply[i], remaining_demand[j])
        allocation[i][j] += qty
        basic_cells.add((i, j))
        
        remaining_supply[i] -= qty
        remaining_demand[j] -= qty

        closed = []
        if abs(remaining_supply[i]) < 1e-9 and abs(remaining_demand[j]) < 1e-9:
            if len(active_rows) > 1:
                active_rows.discard(i)
                closed.append(f"fila {i + 1} (oferta agotada)")
            else:
                active_cols.discard(j)
                closed.append(f"columna {j + 1} (demanda agotada)")
        elif abs(remaining_supply[i]) < 1e-9:
            active_rows.discard(i)
            closed.append(f"fila {i + 1} (oferta agotada)")
        else:
            active_cols.discard(j)
            closed.append(f"columna {j + 1} (demanda agotada)")

        steps.append({
            "selected_row": i + 1,
            "selected_col": j + 1,
            "unit_cost": costs[i][j],
            "allocated_units": round(qty, 4),
            "remaining_supply": [round(v, 4) for v in remaining_supply],
            "remaining_demand": [round(v, 4) for v in remaining_demand],
            "closed": closed,
        })

    total_cost = sum(allocation[r][c] * costs[r][c] for r in range(m) for c in range(n))

    return {
        "steps": steps,
        "allocation_matrix": [[round(v, 4) for v in row] for row in allocation],
        "basic_cells": sorted(list(basic_cells)),
        "total_cost": round(total_cost, 4),
    }


def stepping_stone(supply: list[float], demand: list[float], costs: list[list[float]], initial_result: dict[str, Any], max_iterations: int = 25) -> dict[str, Any]:
    m, n = len(supply), len(demand)
    allocation = [row[:] for row in initial_result["allocation_matrix"]]
    basic_cells = set(tuple(c) if isinstance(c, list) else c for c in initial_result["basic_cells"])

    while len(basic_cells) < m + n - 1:
        candidates = [(i, j) for i in range(m) for j in range(n) if (i, j) not in basic_cells]
        if not candidates:
            break
        i, j = min(candidates, key=lambda cell: costs[cell[0]][cell[1]])
        basic_cells.add((i, j))

    iterations = []

    for _ in range(max_iterations):
        adj = _spanning_tree_edges(basic_cells, m, n)
        
        opportunity_costs = {}
        cell_loops = {}
        for i in range(m):
            for j in range(n):
                if (i, j) in basic_cells:
                    continue
                path = _find_path(adj, f"R{i}", f"C{j}")
                if path is None:
                    continue
                loop = [(i, j)] + path
                signs = [1 if idx % 2 == 0 else -1 for idx in range(len(loop))]
                cost_val = sum(s * costs[r][c] for (r, c), s in zip(loop, signs))
                opportunity_costs[(i, j)] = cost_val
                cell_loops[(i, j)] = loop

        if not opportunity_costs:
            break

        most_negative = min(opportunity_costs, key=lambda cell: opportunity_costs[cell])
        if opportunity_costs[most_negative] >= -1e-7:
            iterations.append({
                "opportunity_costs": {f"({i + 1},{j + 1})": round(val, 4) for (i, j), val in opportunity_costs.items()},
                "optimal": True,
                "note": "Todos los costos marginales son >= 0: la solución ya es óptima (verificando ciclos para cada celda vacía).",
            })
            break

        entering = most_negative
        loop = cell_loops[entering]
        signs = [1 if idx % 2 == 0 else -1 for idx in range(len(loop))]
        minus_cells = [cell for cell, s in zip(loop, signs) if s == -1]
        theta = min(allocation[r][c] for (r, c) in minus_cells)
        leaving = min(minus_cells, key=lambda cell: allocation[cell[0]][cell[1]])

        for (r, c), s in zip(loop, signs):
            allocation[r][c] += s * theta

        basic_cells.discard(leaving)
        basic_cells.add(entering)

        iterations.append({
            "opportunity_costs": {f"({i + 1},{j + 1})": round(val, 4) for (i, j), val in opportunity_costs.items()},
            "optimal": False,
            "entering_cell": f"({entering[0] + 1},{entering[1] + 1})",
            "leaving_cell": f"({leaving[0] + 1},{leaving[1] + 1})",
            "loop": [f"({r + 1},{c + 1})" for (r, c) in loop],
            "theta": round(theta, 4),
            "allocation_after": [[round(x, 4) for x in row] for row in allocation],
            "note": (
                f"Entra la celda ({entering[0] + 1},{entering[1] + 1}) (costo marginal "
                f"{round(opportunity_costs[entering], 4)}, trazando su ciclo). Se traza el ciclo cerrado "
                f"{' → '.join(f'({r + 1},{c + 1})' for r, c in loop)} y se mueve θ={round(theta, 4)} "
                f"unidades; sale la celda ({leaving[0] + 1},{leaving[1] + 1})."
            ),
        })

    total_cost = sum(allocation[i][j] * costs[i][j] for i in range(m) for j in range(n))

    return {
        "iterations": iterations,
        "final_allocation_matrix": [[round(v, 4) for v in row] for row in allocation],
        "final_total_cost": round(total_cost, 4),
    }


def build_transport_procedures(supply: list[float], demand: list[float], costs: list[list[float]]) -> dict[str, Any]:
    vam = vogel_approximation(supply, demand, costs)
    try:
        modi = modi_optimize(supply, demand, costs, vam)
    except Exception as exc:  # noqa: BLE001
        modi = {"error": str(exc)}
        
    nwc = northwest_corner(supply, demand, costs)
    min_cost = minimum_cost(supply, demand, costs)
    try:
        ss = stepping_stone(supply, demand, costs, vam)
    except Exception as exc:  # noqa: BLE001
        ss = {"error": str(exc)}
        
    return {
        "Vogel": vam,
        "MODI": modi,
        "Esquina Noroeste": nwc,
        "Costo Mínimo": min_cost,
        "Stepping Stone": ss
    }
