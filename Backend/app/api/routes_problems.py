from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.db.session import get_session
from app.db.models import Problem, Conversation
from app.schemas import SolveRequest, SolveResponse, SensitivityResponse
from app.ai.classifier import classify_and_extract
from app.solvers.registry import get_solver, default_sensitivity_paths
from app.solvers.sensitivity import parametric_sensitivity

router = APIRouter(prefix="/api/problems", tags=["problems"])


@router.post("/solve", response_model=SolveResponse)
def solve_problem(req: SolveRequest, session: Session = Depends(get_session)):
    """
    Flujo completo pedido:
    1) IA clasifica el enunciado + extrae variables (classify_and_extract)
    2) Se envían esas variables al solver de Python correspondiente
    3) Se guarda todo en DB y se crea una conversación de chat asociada
    """
    try:
        classification = classify_and_extract(req.statement)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Error clasificando con IA: {exc}") from exc

    module_type = classification["module_type"]
    params = classification["params"]

    try:
        solver = get_solver(module_type)
        solution = solver(params)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=422, detail=f"Error al resolver el modelo extraído: {exc}") from exc

    problem = Problem(statement=req.statement, module_type=module_type)
    problem.set_params(params)
    problem.set_solution(solution)
    session.add(problem)
    session.commit()
    session.refresh(problem)

    conversation = Conversation(problem_id=problem.id, title=req.statement[:60])
    session.add(conversation)
    session.commit()
    session.refresh(conversation)

    return SolveResponse(
        problem_id=problem.id,
        module_type=module_type,
        assumptions_note=classification.get("assumptions_note"),
        params=params,
        solution=solution,
        conversation_id=conversation.id,
    )


@router.post("/{problem_id}/sensitivity", response_model=SensitivityResponse)
def run_sensitivity(problem_id: int, session: Session = Depends(get_session)):
    problem = session.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problema no encontrado")

    params = problem.get_params()
    solver = get_solver(problem.module_type)
    paths = default_sensitivity_paths(problem.module_type, params)

    result = parametric_sensitivity(params, solver, paths)
    problem.set_sensitivity(result)
    session.add(problem)
    session.commit()

    return SensitivityResponse(problem_id=problem_id, sensitivity=result)


@router.get("/{problem_id}")
def get_problem(problem_id: int, session: Session = Depends(get_session)):
    problem = session.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problema no encontrado")
    return {
        "id": problem.id,
        "statement": problem.statement,
        "module_type": problem.module_type,
        "params": problem.get_params(),
        "solution": problem.get_solution(),
        "sensitivity": problem.get_sensitivity(),
    }
