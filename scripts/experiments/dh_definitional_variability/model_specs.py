"""Models included in the single definitional-variability experiment."""

from scripts.candidate_generation.model_config import LOCAL_OLLAMA_MODELS


HOSTED_MODELS = {
    "openai": {"provider": "openai", "model": "gpt-4o"},
    "claude": {"provider": "anthropic", "model": "claude-sonnet-4-5"},
    "gemini": {"provider": "gemini", "model": "gemini-2.5-flash"},
    "deepseek": {"provider": "deepseek", "model": "deepseek-chat"},
}

MODEL_SPECS = {
    service: {"provider": "ollama", "model": model}
    for service, model in LOCAL_OLLAMA_MODELS.items()
} | HOSTED_MODELS


def model_spec(service: str) -> dict[str, str]:
    """Return provider and requested model identifier for one service key."""
    try:
        return MODEL_SPECS[service]
    except KeyError as error:
        raise ValueError(f"Unknown experiment model: {service}") from error
