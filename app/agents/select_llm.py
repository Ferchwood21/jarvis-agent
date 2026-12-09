from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama
from app.core.config import settings

def get_llm(*, temperature: float | None = None):
    if temperature is None:
        temperature = settings.TEMPERATURE
    if settings.LLM_PROVIDER == "openai":
        is_luna = settings.OPENAI_MODEL == "gpt-6-luna"
        return ChatOpenAI(
            model=settings.OPENAI_MODEL,
            # Luna supports reasoning with tools on Responses and uses its default temperature.
            temperature=None if is_luna else temperature,
            use_responses_api=True if is_luna else None,
            max_tokens=settings.MAX_TOKENS,
            api_key=settings.OPENAI_API_KEY,
        )
    
    elif settings.LLM_PROVIDER == "gemini":
        return ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            temperature=temperature,
            max_output_tokens=settings.MAX_TOKENS,
            api_key=settings.GOOGLE_API_KEY,
        )
    
    elif settings.LLM_PROVIDER == "ollama":
        return ChatOllama(
            model=settings.OLLAMA_MODEL,
            temperature=temperature,
            base_url=settings.OLLAMA_BASE_URL,
            num_ctx=16384,
        )
    
    else:
        raise ValueError(f"Proveedor no soportado: {settings.LLM_PROVIDER}")
