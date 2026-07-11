from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.db.session import get_session
from app.db.models import Problem, Conversation
from app.schemas import SolveRequest, SolveResponse, SensitivityResponse
from app.ai.classifier import DualVerificationError, classify_and_extract
from app.ai.analysis import generate_analysis, generate_academic_sensitivity
from app.ai.client import MissingApiKeyError
from app.solvers.registry import get_solver, default_sensitivity_paths
from app.solvers.sensitivity import parametric_sensitivity

router = APIRouter(prefix="/api/problems", tags=["problems"])


@router.post("/solve", response_model=SolveResponse)
def solve_problem(req: SolveRequest, session: Session = Depends(get_session)):
    """
    Flujo completo:
    1) DOBLE VERIFICACIÓN: Groq y Gemini clasifican el enunciado + extraen variables
       en paralelo (classify_and_extract). Si no coinciden en el grupo, discuten entre
       ellos (hasta 2 rondas) mostrándose sus justificaciones; si siguen sin coincidir,
       un tercer llamado hace de árbitro y decide el grupo final. Solo con un resultado
       ya consensuado (o arbitrado) se avanza al siguiente paso.
    2) Se envían esas variables al solver de Python correspondiente (scipy/PuLP/NetworkX)
    3) Python corre además el análisis de sensibilidad paramétrico real
    4) Se le devuelve TODO (params + solución + sensibilidad) a la IA para que redacte
       el análisis estructurado (interpretación + sensibilidad) según el tipo de ejercicio
    5) Se guarda todo en DB (incluida la traza de la doble verificación) y se crea una
       conversación de chat asociada a este problema
    """
    try:
        classification = classify_and_extract(req.statement)
    except (MissingApiKeyError, DualVerificationError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Error clasificando con IA: {exc}") from exc

    module_type = classification["module_type"]
    params = classification["params"]
    verification = classification.get("verification")

    try:
        solver = get_solver(module_type)
        solution = solver(params)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=422, detail=f"Error al resolver el modelo extraído: {exc}") from exc

    # Análisis de sensibilidad real (perturbación paramétrica), automático tras resolver
    try:
        paths = default_sensitivity_paths(module_type, params)
        sensitivity = parametric_sensitivity(params, solver, paths) if paths else None
    except Exception:  # noqa: BLE001
        sensitivity = None

    # La IA redacta el análisis estructurado a partir de la solución y sensibilidad REALES
    try:
        ai_analysis = generate_analysis(
            statement=req.statement,
            module_type=module_type,
            params=params,
            solution=solution,
            sensitivity=sensitivity or {},
        )
    except MissingApiKeyError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception:  # noqa: BLE001
        ai_analysis = None  # el problema ya quedó resuelto/guardado aunque el análisis falle

    problem = Problem(statement=req.statement, module_type=module_type)
    problem.set_params(params)
    problem.set_solution(solution)
    if sensitivity is not None:
        problem.set_sensitivity(sensitivity)
    if ai_analysis:
        problem.set_analysis(ai_analysis)
    if verification:
        problem.set_verification(verification)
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
        sensitivity=sensitivity,
        ai_analysis=ai_analysis,
        conversation_id=conversation.id,
        verification=verification,
    )


@router.post("/{problem_id}/sensitivity", response_model=SensitivityResponse)
def run_sensitivity(problem_id: int, session: Session = Depends(get_session)):
    """Recalcula (a demanda) el análisis de sensibilidad y lo vuelve a guardar."""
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

    # Generar análisis de sensibilidad textual y académico a pedido del usuario
    try:
        academic_text = generate_academic_sensitivity(
            statement=problem.statement,
            solution=problem.get_solution(),
            sensitivity=result
        )
    except MissingApiKeyError as e:
        academic_text = str(e)
    except Exception as e:
        academic_text = f"Error al generar el análisis: {str(e)}"

    return SensitivityResponse(problem_id=problem_id, sensitivity=result, ai_analysis=academic_text)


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
        "ai_analysis": problem.get_analysis(),
    }
