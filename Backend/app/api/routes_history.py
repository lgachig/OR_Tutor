from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.db.session import get_session
from app.db.models import Problem

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("")
def list_problems(session: Session = Depends(get_session)):
    problems = session.exec(select(Problem).order_by(Problem.created_at.desc())).all()
    return [
        {
            "id": p.id,
            "statement": p.statement[:120],
            "module_type": p.module_type,
            "created_at": p.created_at.isoformat(),
        }
        for p in problems
    ]
