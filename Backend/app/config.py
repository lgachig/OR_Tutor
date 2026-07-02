from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Configuración centralizada. Lee valores desde el archivo .env
    (ver .env.example) o desde variables de entorno del sistema.

    IMPORTANTE: el único proveedor de IA de este proyecto es Google
    Gemini, usado con function calling forzado (ver app/ai/tools.py y
    app/ai/gemini_schema.py) para extracción estructurada real. Sin
    GEMINI_API_KEY configurada, la app no inventa datos: devuelve un
    error claro pidiendo la key.
    """

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    database_url: str = "sqlite:///./or_tutor.db"

    frontend_origin: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
