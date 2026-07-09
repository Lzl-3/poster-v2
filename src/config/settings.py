"""Application settings loaded from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings:
    # ?? Qwen OpenAI-compatible API ??
    QWEN_BASE_URL: str = os.getenv("QWEN_BASE_URL", "http://127.0.0.1:8000/v1")
    QWEN_API_KEY: str = os.getenv("QWEN_API_KEY", "not-needed")
    QWEN_MODEL_NAME: str = os.getenv("QWEN_MODEL_NAME", "Qwen_Qwen3.5-9B-Q4_K_M.gguf")

    # ?? ComfyUI ??
    COMFYUI_BASE_URL: str = os.getenv("COMFYUI_BASE_URL", "http://127.0.0.1:8188")
    COMFYUI_TIMEOUT_SECONDS: int = int(os.getenv("COMFYUI_TIMEOUT_SECONDS", "600"))

    # ?? Model names ??
    MODEL_GPT_NAME: str = os.getenv("MODEL_GPT_NAME", "gpt-4o")
    MODEL_QWEN_NAME: str = os.getenv("MODEL_QWEN_NAME", "Qwen_Qwen3.5-9B-Q4_K_M.gguf")
    MODEL_DEEPSEEK_NAME: str = os.getenv("MODEL_DEEPSEEK_NAME", "deepseek-chat")

    # ?? Paths ??
    FONT_DIR: Path = Path(os.getenv("FONT_DIR", BASE_DIR / "config" / "fonts"))
    OUTPUT_DIR: Path = Path(os.getenv("OUTPUT_DIR", BASE_DIR / "data" / "output"))
    TEMPLATES_DIR: Path = Path(os.getenv("TEMPLATES_DIR", BASE_DIR / "config" / "templates"))
    WORKFLOWS_DIR: Path = Path(os.getenv("WORKFLOWS_DIR", BASE_DIR / "config" / "workflows"))

    # ?? API keys ??
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")

    # ?? Generation ??
    DEFAULT_SEEDS: list = [182736, 992134, 543210]
    DEFAULT_PROMPT_VERSIONS: list = ["prompt-v1", "prompt-v2"]
    GEN_WIDTH: int = 1920
    GEN_HEIGHT: int = 1088

    # ?? QC Thresholds ??
    QC_MIN_TOTAL_SCORE: float = float(os.getenv("QC_MIN_TOTAL_SCORE", "50.0"))
    QC_MIN_FACE_SCORE: float = float(os.getenv("QC_MIN_FACE_SCORE", "50.0"))
    QC_MAX_TEXT_COVERAGE_PCT: float = float(os.getenv("QC_MAX_TEXT_COVERAGE_PCT", "50.0"))


    # LLM Extraction
    ALLOW_HEURISTIC_FALLBACK: bool = os.getenv('ALLOW_HEURISTIC_FALLBACK', 'false').lower() == 'true'
    LLM_MAX_RETRIES: int = int(os.getenv('LLM_MAX_RETRIES', '3'))
    LLM_RETRY_BACKOFF_BASE: float = float(os.getenv('LLM_RETRY_BACKOFF_BASE', '2.0'))
    LLM_REQUEST_TIMEOUT: int = int(os.getenv('LLM_REQUEST_TIMEOUT', '120'))



settings = Settings()
