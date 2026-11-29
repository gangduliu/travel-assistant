import os
from openai import OpenAI

API_KEY = (
    os.environ.get("GROQ_API_KEY")
    or os.environ.get("OPENROUTER_API_KEY")
    or os.environ.get("OPENAI_API_KEY")
    or "ollama"
)
BASE_URL = os.environ.get("LLM_BASE_URL") or "https://api.groq.com/openai/v1"
MODEL_ID = os.environ.get("LLM_MODEL_ID") or "openai/gpt-oss-120b"
PORT = int(os.environ.get("PORT", 7860))

client = OpenAI(
    base_url=BASE_URL,
    api_key=API_KEY,
)