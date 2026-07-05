"""单条 API 连通性测试。用法: python scripts/test_llm.py"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import get_llm_settings
from lib.llm_client import chat


def main() -> None:
    settings = get_llm_settings()
    print(f"Provider: {settings['provider']}")
    print(f"Model:    {settings['model']}")
    print("-" * 40)

    reply = chat(
        system_prompt="你是一个简洁助手，用一句话回答。",
        user_input="用一句话说明什么是 Prompt 工程。",
    )
    print("API 调用成功！")
    print(f"回复: {reply}")


if __name__ == "__main__":
    main()
