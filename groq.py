import os

import config

GROQ_URL = "https://api.groq.com/openai/v1"
MODELS = getattr(
    config,
    "GROQ_MODELS",
    ["openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b"],
)

def generate_response(prompt: str, model: str | None = None, temperature: float = 0.3, max_tokens: int = 512) -> str:
    key = os.getenv("GROQ_API_KEY") or getattr(config, "GROQ_API_KEY", None)
    if not key or key == "YOUR_GROQ_API_KEY":
        return "Error: Please set GROQ_API_KEY in config.py or the GROQ_API_KEY environment variable."
    if not key.startswith("gsk_"):
        return "Error: GROQ_API_KEY is invalid. Groq API keys start with 'gsk_'; obtain one from the Groq console."

    try:
        from openai import OpenAI
    except ImportError:
        return "Error: The 'openai' package is not installed. Install it with 'python -m pip install openai'."

    client = OpenAI(api_key=key, base_url=GROQ_URL)
    candidates = [model] if model else MODELS

    last_err = None
    for candidate in candidates:
        try:
            extra = {"reasoning_effort": "low"} if "gpt-oss" in candidate else {}
            response = client.chat.completions.create(
                model=candidate,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                **extra
            )
            text = response.choices[0].message.content
            if text and text.strip():
                return text
        except Exception as e:
            last_err = e
            
    return f"Error: Failed to generate response with all models. Last error: {last_err}"
