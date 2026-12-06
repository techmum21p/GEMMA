"""Tests for app.services.medgemma_client.generate (network call patched)."""
import asyncio
import time
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from app.services import medgemma_client

POST = "app.services.medgemma_client._post_generate"


@pytest.mark.asyncio
async def test_payload_defaults():
    with patch(POST, new=AsyncMock(return_value={"response": "hi"})) as post:
        out = await medgemma_client.generate(model="m", prompt="p")
    assert out == "hi"
    assert post.call_args.args[0] == {
        "model": "m", "prompt": "p", "stream": False, "think": False,
    }


@pytest.mark.asyncio
async def test_payload_all_options():
    with patch(POST, new=AsyncMock(return_value={"response": "x"})) as post:
        await medgemma_client.generate(
            model="m", prompt="p", images=["abc"], json_mode=True,
            options={"temperature": 0.1}, think=None,
        )
    payload = post.call_args.args[0]
    assert payload["images"] == ["abc"]
    assert payload["format"] == "json"
    assert payload["options"] == {"temperature": 0.1}
    assert "think" not in payload


@pytest.mark.asyncio
async def test_strips_thinking_block():
    resp = {"response": '<|channel>thought\nreasoning here<channel|>{"a":1}'}
    with patch(POST, new=AsyncMock(return_value=resp)):
        out = await medgemma_client.generate(model="m", prompt="p")
    assert out == '{"a":1}'


@pytest.mark.asyncio
async def test_empty_response_raises_valueerror():
    for text in ("   ", "<|channel>thought\nonly thinking<channel|>"):
        with patch(POST, new=AsyncMock(return_value={"response": text})):
            with pytest.raises(ValueError):
                await medgemma_client.generate(model="m", prompt="p")


@pytest.mark.asyncio
async def test_concurrent_calls_serialise_and_finish():
    spans = []

    async def fake_post(payload, timeout):
        start = time.monotonic()
        await asyncio.sleep(0.05)
        spans.append((start, time.monotonic()))
        return {"response": "ok"}

    with patch(POST, new=fake_post):
        await asyncio.wait_for(
            asyncio.gather(
                medgemma_client.generate(model="m", prompt="a"),
                medgemma_client.generate(model="m", prompt="b"),
            ),
            timeout=2,
        )
    spans.sort()
    assert len(spans) == 2
    assert spans[0][1] <= spans[1][0]


@pytest.mark.asyncio
async def test_http_error_propagates():
    with patch(POST, new=AsyncMock(side_effect=httpx.ConnectError("down"))):
        with pytest.raises(httpx.ConnectError):
            await medgemma_client.generate(model="m", prompt="p")
