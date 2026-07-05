import httpx

from config import get_llm_settings


def chat(system_prompt: str, user_input: str) -> str:
    """调用 LLM，返回 assistant 文本。"""
    settings = get_llm_settings()
    url = f"{settings['base_url']}/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings['api_key']}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings["model"],
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input},
        ],
        "temperature": settings["temperature"],
        "max_tokens": settings["max_tokens"],
    }

    with httpx.Client(timeout=60.0) as client:
        response = client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()

    return data["choices"][0]["message"]["content"].strip()
