import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

PROMPTS_DIR = ROOT / "prompts"
EVAL_DIR = ROOT / "eval"
RESULTS_DIR = EVAL_DIR / "results"

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "deepseek").lower()
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.3"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "1024"))


def get_llm_settings() -> dict:
    if LLM_PROVIDER == "dashscope":
        api_key = os.getenv("DASHSCOPE_API_KEY", "")
        base_url = os.getenv(
            "DASHSCOPE_BASE_URL",
            "https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
        model = os.getenv("DASHSCOPE_MODEL", "qwen-plus")
    else:
        api_key = os.getenv("DEEPSEEK_API_KEY", "")
        base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
        model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    if not api_key or api_key.startswith("sk-your"):
        raise ValueError(
            "未配置 API Key。请复制 .env.example 为 .env 并填入 DEEPSEEK_API_KEY 或 DASHSCOPE_API_KEY"
        )

    return {
        "provider": LLM_PROVIDER,
        "api_key": api_key,
        "base_url": base_url.rstrip("/"),
        "model": model,
        "temperature": LLM_TEMPERATURE,
        "max_tokens": LLM_MAX_TOKENS,
    }
