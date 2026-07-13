from app.solvers.lp_solver import solve_lp
from app.solvers.transport_solver import solve_transport
from app.solvers.network_solver import solve_network
from app.solvers.ilp_solver import solve_ilp
from app.solvers.dynamic_solver import solve_dynamic
from app.solvers.inventory_solver import solve_inventory

SOLVERS = {
    "lp": solve_lp,
    "transporte": solve_transport,
    "redes": solve_network,
    "ilp": solve_ilp,
    "dinamica": solve_dynamic,
    "inventarios": solve_inventory,
}


def get_solver(module_type: str):
    solver = SOLVERS.get(module_type)
    if solver is None:
        raise ValueError(f"Tipo de módulo desconocido: {module_type}")
    return solver


def default_sensitivity_paths(module_type: str, params: dict) -> list[str]:
    """
    Qué parámetros perturbar por defecto en el análisis de sensibilidad
    de cada tipo de módulo (usado por app/solvers/sensitivity.py).
    """
    if module_type == "lp":
        paths = [f"objective.coefficients.{v}" for v in params.get("variables", [])]
        paths += [f"constraints.{i}.rhs" for i in range(len(params.get("constraints", [])))]
        return paths
    if module_type == "ilp":
        return [f"objective.coefficients.{v}" for v in params.get("variables", [])]
    if module_type == "inventarios":
        return [k for k in ("D", "S", "H", "C", "B", "p") if k in params]
    if module_type == "transporte":
        return [f"costs.{i}.{j}" for i in range(len(params.get("costs", []))) for j in range(len(params.get("costs", [[]])[0]))]
    if module_type == "redes":
        return [f"arcs.{i}.weight" for i in range(len(params.get("arcs", [])))]
    if module_type == "dinamica":
        return [f"return_table.{t}.{u}"
                for t in range(len(params.get("return_table", [])))
                for u in range(len(params.get("return_table", [[]])[0]))]
    return []
