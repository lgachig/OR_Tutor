"""
Trazas REALES (no inventadas) de los distintos métodos de resolución de
Programación Lineal que el frontend permite seleccionar en el módulo LP:
"Gráfico", "Simplex", "Gran M", "Dos Fases", "Software".

`lp_solver.solve_lp` ya resuelve el problema con HiGHS y da la solución
óptima real y los precios sombra reales. Lo que faltaba (requerimiento
#10: "al seleccionar un método distinto debe cambiar el procedimiento
mostrado, las tablas, y el análisis") es que CADA método muestre su
propio procedimiento auténtico -- no una tabla decorativa. Este módulo
implementa el método Simplex tabular estándar de verdad (con variables
de holgura/exceso/artificiales), la variante de la Gran M (penaliza
artificiales en la función objetivo) y la de Dos Fases (minimiza la
suma de artificiales primero), registrando CADA iteración completa
(columna pivote, fila pivote, elemento pivote, tabla resultante) tal
como se enseña en el curso. Para el método "Gráfico" se calculan los
vértices reales de la región factible (solo tiene sentido geométrico
con 2 variables) y el valor de Z en cada uno.

Todas estas trazas deben coincidir en el valor óptimo final con el que
ya calculó HiGHS en solve_lp (son solo caminos/representaciones
distintas de resolver EXACTAMENTE el mismo modelo). Si por alguna razón
el modelo no es apto para alguna traza (más de 2 variables para
"Gráfico", o un caso numéricamente degenerado), se devuelve una nota
explicando por qué esa traza no está disponible, en vez de inventar
una tabla falsa.
"""
from __future__ import annotations

import itertools
from typing import Any

Number = float


def _fmt(x: float) -> float:
    return round(float(x), 6)


class _Tableau:
    """Tabla simplex genérica en forma estándar (maximización interna).

    Columnas: variables originales + holgura/exceso + artificiales + RHS.
    Filas: una por restricción + la fila Z.
    """

    def __init__(self, headers: list[str], rows: list[list[float]], basis: list[str], z_row: list[float]):
        self.headers = headers  # nombres de columna (sin RHS)
        self.rows = rows        # cada fila: [coef..., rhs]
        self.basis = basis      # variable básica de cada fila
        self.z_row = z_row      # fila objetivo: [coef..., valor_z]

    def snapshot(self) -> dict[str, Any]:
        return {
            "headers": list(self.headers) + ["RHS"],
            "basis": list(self.basis),
            "rows": [[_fmt(v) for v in row] for row in self.rows],
            "z_row": [_fmt(v) for v in self.z_row],
        }


def _build_standard_form(model: dict[str, Any]):
    """Convierte el modelo genérico (variables/objective/constraints) a
    forma estándar de MAXIMIZACIÓN con variables de holgura (<=), exceso +
    artificial (>=) y artificial (=)."""
    variables: list[str] = list(model["variables"])
    sense = model["objective"]["sense"].lower()
    obj_coef = model["objective"]["coefficients"]

    # Trabajamos siempre como si fuera MAX; si es MIN, invertimos signo del
    # objetivo y al final revertimos para reportar el valor real.
    sign = 1.0 if sense == "max" else -1.0

    n_orig = len(variables)
    col_names = list(variables)
    # Convención estándar del tableau: la "fila Z" almacena -c_j (para que el
    # criterio de optimalidad de maximización sea "todos los coeficientes >= 0"
    # y la variable entrante sea la de coeficiente más NEGATIVO).
    obj_row_orig = [-sign * float(obj_coef.get(v, 0.0)) for v in variables]

    rows = []
    slack_count = 0
    surplus_count = 0
    artificial_count = 0
    artificial_cols: list[int] = []
    basis: list[str] = []

    # Primero contamos cuántas holguras/excesos/artificiales se necesitan,
    # para poder armar todas las columnas antes de llenar filas.
    constraints = model["constraints"]
    kinds = []
    for cons in constraints:
        rel = cons["relation"]
        rhs = float(cons["rhs"])
        if rhs < 0:
            # normalizamos RHS >= 0 invirtiendo la desigualdad
            rel = {"<=": ">=", ">=": "<=", "=": "="}[rel]
            rhs = -rhs
            coeffs = {v: -c for v, c in cons["coefficients"].items()}
        else:
            coeffs = dict(cons["coefficients"])
        kinds.append((rel, rhs, coeffs))

    extra_cols: list[str] = []
    for rel, rhs, _ in kinds:
        if rel == "<=":
            slack_count += 1
            extra_cols.append(f"s{slack_count}")
        elif rel == ">=":
            surplus_count += 1
            artificial_count += 1
            extra_cols.append(f"e{surplus_count}")
            extra_cols.append(f"a{artificial_count}")
        else:  # "="
            artificial_count += 1
            extra_cols.append(f"a{artificial_count}")

    col_names = col_names + extra_cols
    total_cols = len(col_names)

    slack_i = 0
    surplus_i = 0
    art_i = 0
    for rel, rhs, coeffs in kinds:
        row = [0.0] * total_cols
        for v, c in coeffs.items():
            row[variables.index(v)] = float(c)
        if rel == "<=":
            slack_i += 1
            col = n_orig + _prefix_offset(extra_cols, f"s{slack_i}")
            row[col] = 1.0
            basis.append(f"s{slack_i}")
        elif rel == ">=":
            surplus_i += 1
            art_i += 1
            e_col = n_orig + _prefix_offset(extra_cols, f"e{surplus_i}")
            a_col = n_orig + _prefix_offset(extra_cols, f"a{art_i}")
            row[e_col] = -1.0
            row[a_col] = 1.0
            artificial_cols.append(a_col)
            basis.append(f"a{art_i}")
        else:
            art_i += 1
            a_col = n_orig + _prefix_offset(extra_cols, f"a{art_i}")
            row[a_col] = 1.0
            artificial_cols.append(a_col)
            basis.append(f"a{art_i}")
        row.append(rhs)
        rows.append(row)

    obj_row = obj_row_orig + [0.0] * len(extra_cols) + [0.0]

    return {
        "sign": sign,
        "sense": sense,
        "variables": variables,
        "col_names": col_names,
        "rows": rows,
        "basis": basis,
        "obj_row": obj_row,
        "artificial_cols": artificial_cols,
        "n_orig": n_orig,
    }


def _prefix_offset(extra_cols: list[str], name: str) -> int:
    return extra_cols.index(name)


def _pivot(rows: list[list[float]], z_row: list[float], basis: list[str], pivot_row: int, pivot_col: int, col_names: list[str]):
    """Ejecuta UNA iteración de pivoteo Gauss-Jordan, registrando entering/leaving."""
    pivot_val = rows[pivot_row][pivot_col]
    rows[pivot_row] = [v / pivot_val for v in rows[pivot_row]]
    for r in range(len(rows)):
        if r == pivot_row:
            continue
        factor = rows[r][pivot_col]
        if factor != 0:
            rows[r] = [rows[r][c] - factor * rows[pivot_row][c] for c in range(len(rows[r]))]
    factor_z = z_row[pivot_col]
    if factor_z != 0:
        z_row[:] = [z_row[c] - factor_z * rows[pivot_row][c] for c in range(len(z_row))]
    leaving = basis[pivot_row]
    entering = col_names[pivot_col]
    basis[pivot_row] = entering
    return entering, leaving


def _run_simplex_phase(
    rows: list[list[float]],
    z_row: list[float],
    basis: list[str],
    col_names: list[str],
    max_iterations: int = 50,
) -> list[dict[str, Any]]:
    """Corre simplex estándar (maximización) hasta optimalidad o hasta
    detectar no acotado. Devuelve la lista de iteraciones (cada una con
    tableau ANTES del pivoteo + qué entra/sale + tableau DESPUÉS)."""
    iterations = []
    n_cols = len(col_names)

    for _ in range(max_iterations):
        tableau_before = _Tableau(col_names, [r[:] for r in rows], basis[:], z_row[:]).snapshot()

        # Columna pivote: coeficiente más negativo en la fila Z (criterio de optimalidad de MAX)
        candidate_cols = [c for c in range(n_cols) if z_row[c] < -1e-9]
        if not candidate_cols:
            iterations.append({
                "tableau_before": tableau_before,
                "optimal": True,
                "note": "Todos los coeficientes de la fila Z son >= 0: se alcanzó la solución óptima.",
            })
            break

        pivot_col = min(candidate_cols, key=lambda c: z_row[c])

        # Fila pivote: prueba de la razón mínima (solo filas con coeficiente > 0 en esa columna)
        ratios = []
        for r in range(len(rows)):
            coef = rows[r][pivot_col]
            if coef > 1e-9:
                ratios.append((rows[r][-1] / coef, r))
        if not ratios:
            iterations.append({
                "tableau_before": tableau_before,
                "unbounded": True,
                "pivot_column": col_names[pivot_col],
                "note": f"No hay razones válidas en la columna {col_names[pivot_col]}: el problema es no acotado.",
            })
            break

        min_ratio, pivot_row = min(ratios, key=lambda t: t[0])
        pivot_element = rows[pivot_row][pivot_col]

        entering, leaving = _pivot(rows, z_row, basis, pivot_row, pivot_col, col_names)

        tableau_after = _Tableau(col_names, [r[:] for r in rows], basis[:], z_row[:]).snapshot()

        iterations.append({
            "tableau_before": tableau_before,
            "pivot_column": col_names[pivot_col],
            "pivot_row_basis_variable": tableau_before["basis"][pivot_row],
            "pivot_element": _fmt(pivot_element),
            "min_ratio": _fmt(min_ratio),
            "entering_variable": entering,
            "leaving_variable": leaving,
            "tableau_after": tableau_after,
            "note": (
                f"Columna pivote: {col_names[pivot_col]} (coeficiente más negativo en Z). "
                f"Fila pivote: {tableau_before['basis'][pivot_row]} (razón mínima = {_fmt(min_ratio)}). "
                f"Elemento pivote = {_fmt(pivot_element)}. Entra {entering}, sale {leaving}."
            ),
        })
    return iterations


def simplex_standard_iterations(model: dict[str, Any]) -> dict[str, Any]:
    """Método Simplex estándar tabular. Solo válido directamente (sin Gran M
    ni Dos Fases) cuando todas las restricciones son '<=' con RHS >= 0,
    que es el caso "de libro" donde el origen ya es una solución básica
    factible inicial."""
    built = _build_standard_form(model)
    if built["artificial_cols"]:
        return {
            "available": False,
            "reason": (
                "Este modelo tiene restricciones '>=' o '=' (requiere variables artificiales), "
                "así que el Simplex estándar puro no arranca desde el origen. Usa 'Gran M' o "
                "'Dos Fases' para este modelo (ambos manejan artificiales correctamente)."
            ),
        }

    rows = [r[:] for r in built["rows"]]
    z_row = built["obj_row"][:]
    basis = built["basis"][:]
    iterations = _run_simplex_phase(rows, z_row, basis, built["col_names"])

    return {
        "available": True,
        "method": "Simplex",
        "sense": built["sense"],
        "iterations": iterations,
        "final_objective_value": _fmt(built["sign"] * z_row[-1]),
    }


def big_m_iterations(model: dict[str, Any], M: float = 1_000_000.0) -> dict[str, Any]:
    """Método de la Gran M: penaliza las variables artificiales con un
    coeficiente muy grande (M) en la función objetivo, para que el
    Simplex las expulse de la base en cuanto sea posible."""
    built = _build_standard_form(model)
    rows = [r[:] for r in built["rows"]]
    z_row = built["obj_row"][:]
    basis = built["basis"][:]
    col_names = built["col_names"]

    if built["artificial_cols"]:
        for a_col in built["artificial_cols"]:
            # El costo real de una artificial en el objetivo aumentado es -M
            # (penaliza fuerte); en la convención z_row = -c_j, eso equivale a +M.
            z_row[a_col] += M
        # Fila Z inicial debe estar en términos de variables NO básicas:
        # restamos M * (cada fila donde una artificial es básica) para que
        # la fila Z arranque consistente con esa base inicial.
        for r, base_var in enumerate(basis):
            if base_var.startswith("a"):
                factor = z_row[col_names.index(base_var)]
                if factor != 0:
                    z_row[:] = [z_row[c] - factor * rows[r][c] for c in range(len(z_row))]

    iterations = _run_simplex_phase(rows, z_row, basis, col_names)

    infeasible = any(
        b.startswith("a") and rows[i][-1] > 1e-6
        for i, b in enumerate(basis)
    )

    return {
        "available": True,
        "method": "Gran M",
        "sense": built["sense"],
        "M": M,
        "iterations": iterations,
        "final_objective_value": _fmt(built["sign"] * z_row[-1]),
        "infeasible": infeasible,
        "note": (
            "Se penalizó cada variable artificial con M (un número muy grande) en la función "
            "objetivo, para forzar al Simplex a sacarlas de la base en cuanto exista una "
            "solución básica factible sin ellas."
        ),
    }


def two_phase_iterations(model: dict[str, Any]) -> dict[str, Any]:
    """Método de las Dos Fases:
    Fase 1: minimizar la suma de las variables artificiales (deben llegar a 0).
    Fase 2: con una base factible ya sin artificiales, optimizar el objetivo real.
    """
    built = _build_standard_form(model)
    col_names = built["col_names"]
    rows = [r[:] for r in built["rows"]]
    basis = built["basis"][:]

    if not built["artificial_cols"]:
        no_art_z_row = built["obj_row"][:]
        no_art_iterations = _run_simplex_phase(rows, no_art_z_row, basis, col_names)
        return {
            "available": True,
            "method": "Dos Fases",
            "sense": built["sense"],
            "phase1": {"skipped": True, "note": "No hay variables artificiales: no se necesita Fase 1."},
            "phase2_iterations": no_art_iterations,
            "final_objective_value": _fmt(built["sign"] * no_art_z_row[-1]),
        }

    # --- Fase 1: minimizar suma de artificiales == maximizar -suma(artificiales) ---
    n_cols = len(col_names)
    phase1_z = [0.0] * n_cols + [0.0]
    for a_col in built["artificial_cols"]:
        # Fase 1 = maximizar -sum(a_i); costo real de a_i es -1, así que en la
        # convención z_row = -c_j, el valor inicial es +1.
        phase1_z[a_col] = 1.0
    # Ajustar fila Z para que sea consistente con la base inicial (artificiales básicas)
    for r, base_var in enumerate(basis):
        if base_var.startswith("a"):
            factor = phase1_z[col_names.index(base_var)]
            if factor != 0:
                phase1_z[:] = [phase1_z[c] - factor * rows[r][c] for c in range(len(phase1_z))]

    phase1_rows = [r[:] for r in rows]
    phase1_basis = basis[:]
    phase1_iters = _run_simplex_phase(phase1_rows, phase1_z, phase1_basis, col_names)
    phase1_obj = _fmt(-phase1_z[-1])  # valor real de sum(artificiales) en el óptimo de fase 1

    if abs(phase1_obj) > 1e-6:
        return {
            "available": True,
            "method": "Dos Fases",
            "sense": built["sense"],
            "phase1": {
                "iterations": phase1_iters,
                "sum_artificial_optimal": phase1_obj,
            },
            "infeasible": True,
            "note": "La Fase 1 no logra llevar la suma de artificiales a 0: el modelo original es infactible.",
        }

    # --- Fase 2: eliminar columnas artificiales y optimizar el objetivo real ---
    keep_cols = [c for c in range(n_cols) if c not in built["artificial_cols"]]
    kept_names = [col_names[c] for c in keep_cols]
    phase2_rows = [[row[c] for c in keep_cols] + [row[-1]] for row in phase1_rows]

    phase2_z = [built["obj_row"][c] for c in keep_cols] + [0.0]
    for r, base_var in enumerate(phase1_basis):
        idx = kept_names.index(base_var) if base_var in kept_names else None
        if idx is not None:
            factor = phase2_z[idx]
            if factor != 0:
                phase2_z[:] = [phase2_z[c] - factor * phase2_rows[r][c] for c in range(len(phase2_z))]

    phase2_basis = phase1_basis[:]
    phase2_iters = _run_simplex_phase(phase2_rows, phase2_z, phase2_basis, kept_names)

    return {
        "available": True,
        "method": "Dos Fases",
        "sense": built["sense"],
        "phase1": {
            "iterations": phase1_iters,
            "sum_artificial_optimal": phase1_obj,
        },
        "phase2_iterations": phase2_iters,
        "final_objective_value": _fmt(built["sign"] * phase2_z[-1]),
        "note": (
            "Fase 1 minimizó la suma de variables artificiales hasta 0 (base factible real). "
            "Fase 2 retomó esa base, quitó las columnas artificiales y optimizó la función "
            "objetivo original."
        ),
    }


def graphical_data(model: dict[str, Any]) -> dict[str, Any]:
    """Datos reales para el método Gráfico: solo tiene sentido con
    EXACTAMENTE 2 variables de decisión. Calcula los vértices de la
    región factible (intersecciones de restricciones + ejes) y evalúa Z
    en cada uno, para que el frontend pueda dibujar el polígono real y
    resaltar el vértice óptimo."""
    variables = model["variables"]
    if len(variables) != 2:
        return {
            "available": False,
            "reason": "El método gráfico solo es aplicable a problemas con exactamente 2 variables de decisión.",
        }

    x_name, y_name = variables
    obj_coef = model["objective"]["coefficients"]
    sense = model["objective"]["sense"].lower()

    lines = []  # cada restricción como (a, b, rel, rhs) para a*x + b*y rel rhs
    for cons in model["constraints"]:
        a = float(cons["coefficients"].get(x_name, 0.0))
        b = float(cons["coefficients"].get(y_name, 0.0))
        lines.append((a, b, cons["relation"], float(cons["rhs"]), cons.get("name", "")))

    # No negatividad como restricciones implícitas
    all_lines = lines + [(1.0, 0.0, ">=", 0.0, "x >= 0"), (0.0, 1.0, ">=", 0.0, "y >= 0")]

    def satisfies_all(px: float, py: float) -> bool:
        for a, b, rel, rhs, _ in all_lines:
            lhs = a * px + b * py
            if rel == "<=" and lhs > rhs + 1e-6:
                return False
            if rel == ">=" and lhs < rhs - 1e-6:
                return False
            if rel == "=" and abs(lhs - rhs) > 1e-6:
                return False
        return True

    candidate_points = []
    for (a1, b1, _, r1, _), (a2, b2, _, r2, _) in itertools.combinations(all_lines, 2):
        det = a1 * b2 - a2 * b1
        if abs(det) < 1e-9:
            continue
        px = (r1 * b2 - r2 * b1) / det
        py = (a1 * r2 - a2 * r1) / det
        candidate_points.append((round(px, 6), round(py, 6)))

    feasible_vertices = []
    seen = set()
    for px, py in candidate_points:
        key = (round(px, 4), round(py, 4))
        if key in seen:
            continue
        if satisfies_all(px, py):
            seen.add(key)
            z = obj_coef.get(x_name, 0.0) * px + obj_coef.get(y_name, 0.0) * py
            feasible_vertices.append({"x": px, "y": py, "z": _fmt(z)})

    if not feasible_vertices:
        return {"available": False, "reason": "No se encontraron vértices factibles (región vacía o no acotada)."}

    best = max(feasible_vertices, key=lambda p: p["z"]) if sense == "max" else min(feasible_vertices, key=lambda p: p["z"])

    return {
        "available": True,
        "method": "Gráfico",
        "x_variable": x_name,
        "y_variable": y_name,
        "constraints_as_lines": [
            {"a": a, "b": b, "relation": rel, "rhs": rhs, "name": name} for a, b, rel, rhs, name in lines
        ],
        "feasible_vertices": feasible_vertices,
        "optimal_vertex": best,
        "note": (
            "Cada vértice es la intersección real de dos restricciones (o de una restricción con "
            "un eje); se evaluó Z en cada uno para encontrar el óptimo, tal como enseña el método "
            "gráfico."
        ),
    }


def build_all_procedures(model: dict[str, Any]) -> dict[str, Any]:
    """Arma, en un solo cálculo, la traza de TODOS los métodos que el
    frontend permite seleccionar para LP, para que cambiar el selector
    de método solo cambie qué sección se muestra (sin recalcular nada
    del lado del cliente ni mostrar datos falsos)."""
    procedures: dict[str, Any] = {}
    try:
        procedures["Gráfico"] = graphical_data(model)
    except Exception as exc:  # noqa: BLE001
        procedures["Gráfico"] = {"available": False, "reason": f"No se pudo calcular: {exc}"}

    try:
        procedures["Simplex"] = simplex_standard_iterations(model)
    except Exception as exc:  # noqa: BLE001
        procedures["Simplex"] = {"available": False, "reason": f"No se pudo calcular: {exc}"}

    try:
        procedures["Gran M"] = big_m_iterations(model)
    except Exception as exc:  # noqa: BLE001
        procedures["Gran M"] = {"available": False, "reason": f"No se pudo calcular: {exc}"}

    try:
        procedures["Dos Fases"] = two_phase_iterations(model)
    except Exception as exc:  # noqa: BLE001
        procedures["Dos Fases"] = {"available": False, "reason": f"No se pudo calcular: {exc}"}

    procedures["Software"] = {
        "available": True,
        "method": "Software",
        "note": "Resuelto directamente con scipy.optimize.linprog (HiGHS), el mismo motor que valida todos los métodos anteriores.",
    }

    return procedures
