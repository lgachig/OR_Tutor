"""
Solver de Redes y Flujos (usa NetworkX).

JSON de entrada esperado:
{
  "subtype": "shortest_path" | "mst" | "max_flow" | "min_cost_flow" | "assignment",
  "nodes": ["A","B","C","D","E","F"],
  "arcs": [{"from":"A","to":"B","weight":4}, ...],
  "source": "A",     // para shortest_path / max_flow
  "sink": "F",       // para shortest_path / max_flow
  "directed": true,
  // Para "assignment":
  "cost_matrix": [[...]], "workers": [...], "tasks": [...]
}
"""
from __future__ import annotations

from typing import Any

import networkx as nx
from scipy.optimize import linear_sum_assignment
import numpy as np

from app.solvers.network_trace import (
    dijkstra_steps,
    kruskal_steps,
    ford_fulkerson_steps,
    hungarian_steps,
)


def _build_graph(model: dict[str, Any]):
    G = nx.DiGraph() if model.get("directed", True) else nx.Graph()
    G.add_nodes_from(model["nodes"])
    for arc in model["arcs"]:
        G.add_edge(arc["from"], arc["to"], weight=arc.get("weight", 1), capacity=arc.get("capacity", arc.get("weight", 1)))
    return G


def solve_network(model: dict[str, Any]) -> dict[str, Any]:
    subtype = model.get("subtype", "shortest_path")

    if subtype == "assignment":
        return _solve_assignment(model)

    G = _build_graph(model)

    if subtype == "shortest_path":
        source, sink = model["source"], model["sink"]
        try:
            path = nx.dijkstra_path(G, source, sink, weight="weight")
            length = nx.dijkstra_path_length(G, source, sink, weight="weight")
        except nx.NetworkXNoPath:
            return {"status": "no_path", "message": f"No existe ruta de {source} a {sink}"}
        try:
            trace = dijkstra_steps(model["nodes"], model["arcs"], source, sink)
            trace["matches_networkx"] = (
                trace.get("available") and abs(trace["shortest_distance"] - length) < 1e-4
            )
        except Exception as exc:  # noqa: BLE001
            trace = {"available": False, "reason": str(exc)}
        return {
            "status": "optimal", "subtype": subtype,
            "optimal_path": path, "objective_value": length, "total_distance": length,
            "procedure": trace,
        }

    if subtype == "mst":
        T = nx.minimum_spanning_tree(G.to_undirected() if G.is_directed() else G, weight="weight")
        edges = [{"from": u, "to": v, "weight": d["weight"]} for u, v, d in T.edges(data=True)]
        total = sum(e["weight"] for e in edges)
        try:
            trace = kruskal_steps(model["nodes"], model["arcs"])
            trace["matches_networkx"] = abs(trace["total_weight"] - total) < 1e-4
        except Exception as exc:  # noqa: BLE001
            trace = {"error": str(exc)}
        return {"status": "optimal", "subtype": subtype, "tree_edges": edges, "objective_value": total, "procedure": trace}

    if subtype == "max_flow":
        source, sink = model["source"], model["sink"]
        flow_value, flow_dict = nx.maximum_flow(G, source, sink, capacity="capacity")
        flows = [
            {"from": u, "to": v, "flow": f}
            for u, nbrs in flow_dict.items() for v, f in nbrs.items() if f > 0
        ]
        try:
            trace = ford_fulkerson_steps(model["nodes"], model["arcs"], source, sink)
            trace["matches_networkx"] = abs(trace["max_flow_value"] - flow_value) < 1e-4
        except Exception as exc:  # noqa: BLE001
            trace = {"error": str(exc)}
        return {"status": "optimal", "subtype": subtype, "max_flow_value": flow_value,
                "objective_value": flow_value, "flows": flows, "procedure": trace}

    if subtype == "min_cost_flow":
        # requiere "demand" por nodo (positivo = sumidero, negativo = fuente) en el modelo
        for node, d in model.get("node_demands", {}).items():
            G.nodes[node]["demand"] = d
        for u, v, data in G.edges(data=True):
            data["weight"] = data.get("weight", 1)
        flow_cost, flow_dict = nx.network_simplex(G)
        flows = [
            {"from": u, "to": v, "flow": f}
            for u, nbrs in flow_dict.items() for v, f in nbrs.items() if f > 0
        ]
        return {"status": "optimal", "subtype": subtype, "objective_value": flow_cost, "flows": flows}

    return {"status": "error", "message": f"Subtipo de red no soportado: {subtype}"}


def _solve_assignment(model: dict[str, Any]) -> dict[str, Any]:
    cost = np.array(model["cost_matrix"], dtype=float)
    workers = model.get("workers", [f"W{i+1}" for i in range(cost.shape[0])])
    tasks = model.get("tasks", [f"T{j+1}" for j in range(cost.shape[1])])
    maximize = model.get("maximize", False)

    row_ind, col_ind = linear_sum_assignment(cost, maximize=maximize)
    total = float(cost[row_ind, col_ind].sum())
    assignment = [{"worker": workers[i], "task": tasks[j], "cost": float(cost[i, j])}
                  for i, j in zip(row_ind, col_ind)]

    try:
        matrix_for_trace = model["cost_matrix"] if not maximize else [
            [max(max(r) for r in model["cost_matrix"]) - v for v in row] for row in model["cost_matrix"]
        ]
        trace = hungarian_steps(matrix_for_trace)
        if maximize:
            trace["note"] = "Como el objetivo es maximizar, primero se transformó la matriz (M - costo) y luego se aplicó el método Húngaro estándar de minimización. " + trace.get("note", "")
    except Exception as exc:  # noqa: BLE001
        trace = {"error": str(exc)}

    return {
        "status": "optimal", "subtype": "assignment",
        "objective_value": total, "assignment": assignment,
        "procedure": trace,
    }
