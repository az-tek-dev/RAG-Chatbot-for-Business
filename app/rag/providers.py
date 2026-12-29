from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings, ChatOpenAI, OpenAIEmbeddings

from app.config import Settings
from app.core.exceptions import ValidationError


def build_chat_model(settings: Settings) -> BaseChatModel:
    provider = settings.llm_provider.lower()
    common = {
        "temperature": settings.llm_temperature,
        "max_tokens": settings.llm_max_tokens,
        "timeout": settings.llm_timeout_seconds,
    }
    if provider == "openai":
        _require(settings.openai_api_key, "OPENAI_API_KEY")
        return ChatOpenAI(
            model=settings.llm_model,
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            **common,
        )
    if provider == "azure":
        _require(settings.azure_openai_api_key, "AZURE_OPENAI_API_KEY")
        _require(settings.azure_openai_endpoint, "AZURE_OPENAI_ENDPOINT")
        deployment = settings.azure_openai_chat_deployment or settings.llm_model
        return AzureChatOpenAI(
            azure_deployment=deployment,
            api_key=settings.azure_openai_api_key,
            azure_endpoint=settings.azure_openai_endpoint,
            api_version=settings.azure_openai_api_version,
            **common,
        )
    if provider == "groq":
        _require(settings.groq_api_key, "GROQ_API_KEY")
        return ChatOpenAI(
            model=settings.llm_model,
            api_key=settings.groq_api_key,
            base_url=settings.groq_base_url,
            **common,
        )
    if provider == "ollama":
        return ChatOpenAI(
            model=settings.llm_model,
            api_key="ollama",
            base_url=f"{settings.ollama_base_url.rstrip('/')}/v1",
            **common,
        )
    raise ValidationError(f"Unsupported LLM provider: {settings.llm_provider}")


def build_embeddings(settings: Settings) -> Embeddings:
    provider = settings.embedding_provider.lower()
    if provider == "openai":
        _require(settings.openai_api_key, "OPENAI_API_KEY")
        kwargs = {
            "model": settings.embedding_model,
            "api_key": settings.openai_api_key,
            "base_url": settings.openai_base_url,
        }
        if settings.embedding_dimensions:
            kwargs["dimensions"] = settings.embedding_dimensions
        return OpenAIEmbeddings(**kwargs)
    if provider == "azure":
        _require(settings.azure_openai_api_key, "AZURE_OPENAI_API_KEY")
        deployment = settings.azure_openai_embedding_deployment or settings.embedding_model
        return AzureOpenAIEmbeddings(
            azure_deployment=deployment,
            api_key=settings.azure_openai_api_key,
            azure_endpoint=settings.azure_openai_endpoint,
            api_version=settings.azure_openai_api_version,
        )
    if provider == "ollama":
        return OpenAIEmbeddings(
            model=settings.embedding_model,
            api_key="ollama",
            base_url=f"{settings.ollama_base_url.rstrip('/')}/v1",
        )
    raise ValidationError(f"Unsupported embedding provider: {settings.embedding_provider}")


def _require(value: str, name: str) -> None:
    if not value:
        raise ValidationError(f"{name} is required for the selected provider")
