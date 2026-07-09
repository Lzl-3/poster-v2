"""Route requests to different AI models via x-model header."""

from src.contracts.schemas import ModelName
from src.contracts.errors import ErrorCode
from src.config.settings import settings


class ModelRouter:
    """Resolve x-model header to actual model configuration."""

    VALID_MODELS = {"gpt", "qwen", "deepseek"}

    @classmethod
    def resolve(cls, raw_header: str | None) -> tuple[str, str | None]:
        """
        Resolve x-model header to model name.
        Returns (model_name, error_or_none).
        """
        if not raw_header:
            return settings.MODEL_QWEN_NAME, None  # default

        raw = raw_header.strip().lower()

        if raw not in cls.VALID_MODELS:
            return "", f"Invalid x-model: {raw}. Valid: gpt, qwen, deepseek"

        if raw == "gpt":
            return settings.MODEL_GPT_NAME, None
        elif raw == "qwen":
            return settings.MODEL_QWEN_NAME, None
        elif raw == "deepseek":
            return settings.MODEL_DEEPSEEK_NAME, None

        return "", "Unknown model"
