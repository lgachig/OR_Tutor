from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.db.session import get_session
from app.db.models import Problem, Conversation, Message
from app.schemas import ChatRequest, ChatResponse, GeneralChatRequest
from app.ai.tutor import chat_turn, chat_turn_general
from app.ai.client import MissingApiKeyError

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/general", response_model=ChatResponse)
def send_general_message(req: GeneralChatRequest):
    try:
        result = chat_turn_general(
            history=req.history,
            user_message=req.message,
        )
    except MissingApiKeyError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Error en el chat con IA: {exc}") from exc
    
    return ChatResponse(reply=result["reply"], tool_calls=[])


@router.post("", response_model=ChatResponse)
def send_message(req: ChatRequest, session: Session = Depends(get_session)):
    conversation = session.get(Conversation, req.conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    problem = session.get(Problem, conversation.problem_id) if conversation.problem_id else None
    if not problem:
        raise HTTPException(status_code=400, detail="Esta conversación no tiene un problema asociado")

    history_rows = session.exec(
        select(Message).where(Message.conversation_id == conversation.id).order_by(Message.id)
    ).all()
    history = [{"role": m.role, "content": m.content} for m in history_rows if m.role in ("user", "assistant")]

    try:
        result = chat_turn(
            session=session,
            problem=problem,
            history=history,
            user_message=req.message,
        )
    except MissingApiKeyError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Error en el chat con IA: {exc}") from exc

    # Persistimos ambos mensajes para que la próxima llamada tenga el historial completo
    session.add(Message(conversation_id=conversation.id, role="user", content=req.message))
    session.add(Message(conversation_id=conversation.id, role="assistant", content=result["reply"]))
    session.commit()

    return ChatResponse(reply=result["reply"], tool_calls=result["tool_calls"])


@router.get("/{conversation_id}/history")
def get_history(conversation_id: int, session: Session = Depends(get_session)):
    conversation = session.get(Conversation, conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    rows = session.exec(
        select(Message).where(Message.conversation_id == conversation_id).order_by(Message.id)
    ).all()
    return [{"role": m.role, "content": m.content, "created_at": m.created_at.isoformat()} for m in rows]
