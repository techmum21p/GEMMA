"""
Shared MedGemma client — one place that talks to Ollama's /api/generate.

Every call is serialised through the shared Ollama semaphore and sends
`think: false` by default so the model returns only the final answer.
"""
import re

import httpx

from app.core.config import settings
from app.services import ollama_lock

_THINKING_RE = re.compile(r"<\|channel>thought\n.*?<channel\|>", re.DOTALL)


async def _post_generate(payload: dict, timeout: float) -> dict:
    """POST to Ollama /api/generate and return the parsed JSON body."""
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(
            f"{settings.OLLAMA_BASE_URL}/api/generate", json=payload
        )
        resp.raise_for_status()
        return resp.json()


async def generate(
    *,
    model: str,
    prompt: str,
    images: list[str] | None = None,
    json_mode: bool = False,
    options: dict | None = None,
    think: bool | None = False,
    timeout: float = 180.0,
) -> str:
    """Run one non-streaming generation and return the cleaned response text."""
    payload: dict = {"model": model, "prompt": prompt, "stream": False}
    if json_mode:
        payload["format"] = "json"
    if images:
        payload["images"] = images
    if think is not None:
        payload["think"] = think
    if options:
        payload["options"] = options

    async with ollama_lock.get():
        data = await _post_generate(payload, timeout)

    text = _THINKING_RE.sub("", data.get("response", "")).strip()
    if not text:
        raise ValueError(f"Empty response from {model}")
    return text
