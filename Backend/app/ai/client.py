from anthropic import Anthropic

from app.config import settings

_client: Anthropic | None = None


def get_client() -> Anthropic:
    global _client
    if _client is None:
        if not settings.anthropic_api_key:
            raise RuntimeError(
                "Falta ANTHROPIC_API_KEY. Copia .env.example a .env y coloca tu API key "
                "(la consigues en https://console.anthropic.com/settings/keys)."
            )
        _client = Anthropic(api_key=settings.anthropic_api_key)
    return _client
