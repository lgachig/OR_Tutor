from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Configuración centralizada. Lee valores desde el archivo .env
    (ver .env.example) o desde variables de entorno del sistema.

    IMPORTANTE: el único proveedor de IA de este proyecto es Google
    Gemini, usado con function calling forzado (ver app/ai/tools.py y
    app/ai/gemini_schema.py) para extracción estructurada real. Sin
    ninguna GEMINI_API_KEY configurada, la app no inventa datos: devuelve
    un error claro pidiendo la key.

    SOPORTE MULTI-KEY: además de `gemini_api_key` (compatibilidad hacia
    atrás, una sola key), se puede definir `gemini_api_keys` con varias
    keys separadas por coma. app/ai/key_manager.py administra la rotación
    automática entre ellas cuando una agota su cuota (HTTP 429 / mensajes
    de "quota exceeded" / "RESOURCE_EXHAUSTED").
    """

    gemini_api_key: str = ""
    gemini_api_keys: str = ""  # "key1,key2,key3" — tiene prioridad sobre gemini_api_key si viene con más de una key
    gemini_model: str = "gemini-2.5-flash"
    
    groq_api_key: str = ""
    groq_api_keys: str = ""  # "key1,key2,key3" — rotación automática como Gemini
    groq_model: str = "llama-3.3-70b-versatile"

    use_ollama: bool = False
    ollama_model: str = "llama3.1"
    ollama_base_url: str = "http://localhost:11434/v1"

    database_url: str = "sqlite:///./or_tutor.db"

    frontend_origin: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    def resolved_api_keys(self) -> list[str]:
        """Une gemini_api_keys (CSV) y gemini_api_key (single) en una lista
        de keys únicas, preservando el orden de declaración."""
        keys: list[str] = []
        for raw in (self.gemini_api_keys or "").split(","):
            key = raw.strip()
            if key and key not in keys:
                keys.append(key)
        single = (self.gemini_api_key or "").strip()
        if single and single not in keys:
            keys.append(single)
        return keys

    def resolved_groq_keys(self) -> list[str]:
        """Une groq_api_keys (CSV) y groq_api_key (single) en una lista
        de keys únicas, preservando el orden de declaración."""
        keys: list[str] = []
        for raw in (self.groq_api_keys or "").split(","):
            key = raw.strip()
            if key and key not in keys:
                keys.append(key)
        single = (self.groq_api_key or "").strip()
        if single and single not in keys:
            keys.append(single)
        return keys


settings = Settings()
