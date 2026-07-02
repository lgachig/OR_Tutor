from sqlmodel import SQLModel, create_engine, Session

from app.config import settings

connect_args = {"check_same_thread": False} if "sqlite" in settings.database_url else {}
engine = create_engine(settings.database_url, echo=False, connect_args=connect_args)


def init_db() -> None:
    """Crea todas las tablas si no existen. Se llama al arrancar la app."""
    SQLModel.metadata.create_all(engine)


def get_session():
    """Dependency de FastAPI: entrega una sesión de DB por request."""
    with Session(engine) as session:
        yield session
