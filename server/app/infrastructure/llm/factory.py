from app.infrastructure.llm.port import LLMPort
from app.infrastructure.llm.openai_adapter import OpenAIAdapter
from app.infrastructure.llm.ollama_adapter import OllamaAdapter
from app.config import settings


def get_llm_adapter() -> LLMPort:
    if settings.LLM_PROVIDER == "OPENAI":
        return OpenAIAdapter(api_key=settings.OPENAI_API_KEY)
    return OllamaAdapter(endpoint=settings.OLLAMA_ENDPOINT)
