import os
import time
import requests

from pathlib import Path
from dotenv import load_dotenv


def call_llm(system_prompt, user_prompt):

    load_dotenv(
        Path(__file__).resolve().parents[1] / ".env",
        override=True
    )

    api_key = os.getenv("LLM_API_KEY")
    base_url = os.getenv("LLM_BASE_URL")
    model = os.getenv("LLM_MODEL")

    if not all([api_key, base_url, model]):
        raise ValueError("Missing LLM configuration")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        "temperature": 0.1
    }

    url = f"{base_url.rstrip('/')}/chat/completions"

    for attempt in range(3):

        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=90
        )

        if response.status_code == 200:
            return response.json()[
                "choices"
            ][0]["message"]["content"]

        print(
            f"Attempt {attempt + 1}: "
            f"HTTP {response.status_code}"
        )

        if response.status_code in (500, 502, 503, 504):
            if attempt < 2:
                delay = 5 * (2 ** attempt)
                print(f"Retrying in {delay} seconds")
                time.sleep(delay)
                continue

        raise RuntimeError(
            f"LLM API Error: {response.status_code}\n"
            f"{response.text}"
        )