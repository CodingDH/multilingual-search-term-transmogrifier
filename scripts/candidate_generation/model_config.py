"""Shared local-model configuration for production and controlled experiments."""

LOCAL_OLLAMA_MODELS = {
    "llama": "llama3.1:latest",
    "gemma": "gemma3:12b",
    "qwen": "qwen2.5:7b",
    "mistral": "mistral:7b",
}

OLLAMA_LLAMA_MODEL = LOCAL_OLLAMA_MODELS["llama"]
OLLAMA_GEMMA_MODEL = LOCAL_OLLAMA_MODELS["gemma"]
OLLAMA_QWEN_MODEL = LOCAL_OLLAMA_MODELS["qwen"]
OLLAMA_MISTRAL_MODEL = LOCAL_OLLAMA_MODELS["mistral"]
