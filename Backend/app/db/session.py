from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy import inspect, text

from app.config import settings

connect_args = {"check_same_thread": False} if "sqlite" in settings.database_url else {}
engine = create_engine(settings.database_url, echo=False, connect_args=connect_args)


def init_db() -> None:
    """Crea tablas faltantes y aplica ajustes mínimos de esquema al arrancar."""
    SQLModel.metadata.create_all(engine)

    inspector = inspect(engine)
    if "problem" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("problem")}
        if "analysis_text" not in columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE problem ADD COLUMN analysis_text TEXT"))
        if "verification_json" not in columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE problem ADD COLUMN verification_json TEXT"))


def get_session():
    """Dependency de FastAPI: entrega una sesión de DB por request."""
    with Session(engine) as session:
        yield session
