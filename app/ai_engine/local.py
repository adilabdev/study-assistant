import json
import os
import urllib.request

from dotenv import load_dotenv

OLLAMA_URL = "http://localhost:11434/api/generate"


def generate_local(prompt: str, model: str | None = None, opener=urllib.request.urlopen) -> str:
    load_dotenv()
    model = model or os.environ["LOCAL_MODEL"]
    body = json.dumps({"model": model, "prompt": prompt, "stream": False, "think": False,
                       "options": {"temperature": 0}}).encode("utf-8")
    request = urllib.request.Request(OLLAMA_URL, data=body, headers={"Content-Type": "application/json"})
    with opener(request, timeout=600) as response:
        text = json.load(response)["response"]
    if not text:
        raise RuntimeError("model returned no text")
    return text