"""
Second opinion: MedGemma 2 independently rates the same patient.

It never sees Gemma 4's output, and the result is only a notice attached to the
response. It must never change triage_level. Every failure degrades to None.
"""
import asyncio
import json
import logging

from app.core.config import settings
from app.prompts.second_opinion_prompt import build_second_opinion_prompt
from app.services.medgemma_client import generate

logger = logging.getLogger(__name__)

LEVEL_ORDER = {"GREEN": 0, "YELLOW": 1, "RED": 2}


def compare_levels(primary: str, second: str) -> str:
    p, s = LEVEL_ORDER[primary], LEVEL_ORDER[second]
    if s > p:
        return "second_higher"
    if s < p:
        return "second_lower"
    return "agree"


async def get_second_opinion(patient_data: dict) -> dict | None:
    try:
        raw = await generate(
            model=settings.MEDGEMMA_MODEL,
            prompt=build_second_opinion_prompt(patient_data),
            json_mode=True,
            think=False,
            options={"temperature": 0.1, "num_ctx": 4096, "num_predict": 256},
            timeout=120.0,
        )
        data = json.loads(raw)
        level = str(data["level"]).strip().upper()
        if level not in LEVEL_ORDER:
            raise ValueError(f"invalid level: {level!r}")
        reason = data.get("reason")
        reason = str(reason).strip() if reason is not None else ""
        return {"level": level, "reason": reason}
    except Exception as e:
        logger.warning(f"second opinion unavailable: {e}")
        return None


async def attach_second_opinion(
    patient_data: dict, result: dict, timeout: float = 60.0
) -> dict:
    result["second_opinion"] = None
    if result.get("is_fallback"):
        return result
    try:
        # asyncio.timeout runs inline (wait_for would spawn a new task that can
        # lose ollama_lock to a prefetch task created earlier).
        async with asyncio.timeout(timeout):
            opinion = await get_second_opinion(patient_data)
        primary = result.get("triage_level")
        if opinion is None or primary not in LEVEL_ORDER:
            return result
        relation = compare_levels(primary, opinion["level"])
        result["second_opinion"] = {
            "level": opinion["level"],
            "reason": opinion["reason"],
            "relation": relation,
            "flag": relation == "second_higher",
        }
        if relation != "agree":
            logger.info(
                f"second-opinion disagreement: gemma4={primary} "
                f"medgemma2={opinion['level']} reason={opinion['reason'][:200]!r}"
            )
    except Exception as e:
        logger.warning(f"second opinion skipped: {e}")
        result["second_opinion"] = None
    return result
