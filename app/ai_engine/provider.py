import os
import sys

from dotenv import load_dotenv


def generate(prompt: str, provider: str | None = None) -> str:
    load_dotenv()
    provider = provider or os.getenv("MODEL_PROVIDER", "local")
    if provider == "local":
        from app.ai_engine.local import generate_local

        return generate_local(prompt)
    if provider == "online":
        from app.ai_engine.gemini import generate as generate_online

        return generate_online(prompt)
    raise ValueError(f"unknown provider: {provider}")


if __name__ == "__main__":
    chosen = sys.argv[1] if len(sys.argv) > 1 else None
    print(generate("Reply with the single word: ready", chosen))