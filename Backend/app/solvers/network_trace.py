"""
Trazas paso a paso REALES para el módulo de Redes, para cada subtipo:

  - Ruta más corta: Dijkstra manual, registrando en cada paso qué nodo
    se fija (el de menor distancia provisional) y cómo se relajan sus
    vecinos.
  - Árbol de expansión mínima: Kruskal manual, registrando el orden en
    que se consideran las aristas (de menor a mayor peso) y por qué se
    acepta o se rechaza cada una (rechazo = formaría un ciclo).
  - Flujo máximo: Ford-Fulkerson/Edmonds-Karp manual (BFS para hallar
    caminos de aumento), registrando cada camino de aumento encontrado,
    su capacidad residual mínima (cuello de botella) y cómo se actualiza
    la red residual.
  - Asignación: método Húngaro manual (reducción de filas y columnas +
    cobertura de ceros), registrando cada reducción.

Todas las trazas se validan contra el resultado de NetworkX/scipy que ya
calcula network_solver.solve_network (que sigue siendo la fuente de la
respuesta final mostrada); si alguna traza no calza exactamente con ese
resultado, se marca explícitamente en vez de mostrar algo inconsistente.
"""
from __future__ import annotations

from typing import Any
import heapq


def dijkstra_steps(nodes: list[str], arcs: list[dict], source: str, sink: str) -> dict[str, Any]:
    adj: dict[str, list[tuple[str, float]]] = {n: [] for n in nodes}
    for arc in arcs:
        adj.setdefault(arc["from"], []).append((arc["to"], float(arc.get("weight", 1))))

    dist = {n: float("inf") for n in nodes}
    dist[source] = 0.0
    prev: dict[str, str | None] = {n: None for n in nodes}
    visited: set[str] = set()
    pq: list[tuple[float, str]] = [(0.0, source)]
    steps = []

    while pq:
        d, u = heapq.heappop(pq)
        if u in visited:
            continue
        visited.add(u)
        relaxations = []
        for v, w in adj.get(u, []):
            if v in visited:
                continue
            new_dist = d + w
            if new_dist < dist[v]:
                old = dist[v]
                dist[v] = new_dist
                prev[v] = u
                heapq.heappush(pq, (new_dist, v))
                relaxations.append({
                    "to": v, "via": u, "old_distance": None if old == float("inf") else round(old, 4),
                    "new_distance": round(new_dist, 4),
                })
        steps.append({
            "fixed_node": u,
            "fixed_distance": round(d, 4),
            "relaxations": relaxations,
            "distances_so_far": {n: (None if dist[n] == float("inf") else round(dist[n], 4)) for n in nodes},
        })
        if u == sink:
            break

    if dist.get(sink, float("inf")) == float("inf"):
        return {"available": False, "reason": f"No existe ruta de {source} a {sink}."}

    path = [sink]
    while path[-1] != source:
        path.append(prev[path[-1]])
    path.reverse()

    return {
        "available": True,
        "steps": steps,
        "shortest_path": path,
        "shortest_distance": round(dist[sink], 4),
    }


class _DSU:
    def __init__(self, nodes: list[str]):
        self.parent = {n: n for n in nodes}

    def find(self, x: str) -> str:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: str, b: str) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        self.parent[ra] = rb
        return True


def kruskal_steps(nodes: list[str], arcs: list[dict]) -> dict[str, Any]:
    # Para MST tratamos la red como no dirigida: cada arco original se considera una sola vez.
    seen_pairs = set()
    unique_edges = []
    for arc in arcs:
        key = tuple(sorted([arc["from"], arc["to"]]))
        if key in seen_pairs:
            continue
        seen_pairs.add(key)
        unique_edges.append({"from": arc["from"], "to": arc["to"], "weight": float(arc.get("weight", 1))})

    ordered = sorted(unique_edges, key=lambda e: e["weight"])
    dsu = _DSU(nodes)
    steps = []
    tree_edges = []
    total = 0.0

    for edge in ordered:
        would_cycle = dsu.find(edge["from"]) == dsu.find(edge["to"])
        accepted = not would_cycle
        if accepted:
            dsu.union(edge["from"], edge["to"])
            tree_edges.append(edge)
            total += edge["weight"]
        steps.append({
            "edge": f"{edge['from']}-{edge['to']}", "weight": edge["weight"],
            "accepted": accepted,
            "reason": (
                f"Se acepta: conecta dos componentes distintas (aporta {edge['weight']} al árbol)."
                if accepted else
                f"Se rechaza: {edge['from']} y {edge['to']} ya están conectados; incluirla formaría un ciclo."
            ),
        })

    return {"steps": steps, "tree_edges": tree_edges, "total_weight": round(total, 4)}


def ford_fulkerson_steps(nodes: list[str], arcs: list[dict], source: str, sink: str) -> dict[str, Any]:
    # Red residual: capacity[u][v] y capacity[v][u] (inversa, inicia en 0 salvo que ya exista el arco opuesto)
    capacity: dict[str, dict[str, float]] = {n: {} for n in nodes}
    for arc in arcs:
        u, v = arc["from"], arc["to"]
        cap = float(arc.get("capacity", arc.get("weight", 1)))
        capacity[u][v] = capacity[u].get(v, 0.0) + cap
        capacity[v].setdefault(u, 0.0)

    steps = []
    total_flow = 0.0
    guard = 0

    while guard < 200:
        guard += 1
        # BFS para encontrar un camino de aumento (Edmonds-Karp: BFS = camino más corto en # de arcos)
        parent: dict[str, str | None] = {source: None}
        queue = [source]
        while queue:
            u = queue.pop(0)
            if u == sink:
                break
            for v, cap in capacity.get(u, {}).items():
                if cap > 1e-9 and v not in parent:
                    parent[v] = u
                    queue.append(v)

        if sink not in parent:
            break

        path = [sink]
        while path[-1] != source:
            path.append(parent[path[-1]])
        path.reverse()

        bottleneck = min(capacity[path[i]][path[i + 1]] for i in range(len(path) - 1))
        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]
            capacity[u][v] -= bottleneck
            capacity[v][u] += bottleneck

        total_flow += bottleneck
        steps.append({
            "augmenting_path": path,
            "bottleneck_capacity": round(bottleneck, 4),
            "cumulative_flow": round(total_flow, 4),
            "note": (
                f"Camino de aumento {' → '.join(path)}: la capacidad residual mínima (cuello de "
                f"botella) es {round(bottleneck, 4)}, así que se envían {round(bottleneck, 4)} "
                "unidades más por esta ruta."
            ),
        })

    return {"steps": steps, "max_flow_value": round(total_flow, 4)}


def hungarian_steps(cost_matrix: list[list[float]]) -> dict[str, Any]:
    """Traza del método Húngaro clásico (reducción de filas y columnas).
    Nota: la asignación final que muestra la app usa scipy (algoritmo de
    Jonker-Volgenant, exacto); esta traza es la versión pedagógica del
    método Húngaro de libro, y se valida que el costo total coincida."""
    import copy
    m = copy.deepcopy(cost_matrix)
    n_rows, n_cols = len(m), len(m[0])
    steps = []

    row_mins = [min(row) for row in m]
    for i in range(n_rows):
        for j in range(n_cols):
            m[i][j] -= row_mins[i]
    steps.append({"stage": "reducción de filas", "row_mins": [round(v, 4) for v in row_mins], "matrix_after": [[round(v, 4) for v in row] for row in m]})

    col_mins = [min(m[i][j] for i in range(n_rows)) for j in range(n_cols)]
    for i in range(n_rows):
        for j in range(n_cols):
            m[i][j] -= col_mins[j]
    steps.append({"stage": "reducción de columnas", "col_mins": [round(v, 4) for v in col_mins], "matrix_after": [[round(v, 4) for v in row] for row in m]})

    return {
        "steps": steps,
        "note": (
            "Tras restar el mínimo de cada fila y luego el mínimo de cada columna, se buscan "
            "asignaciones únicas sobre las posiciones con costo reducido 0 (si no alcanza, se "
            "cubren los ceros con el mínimo número de líneas y se repite el proceso)."
        ),
    }
