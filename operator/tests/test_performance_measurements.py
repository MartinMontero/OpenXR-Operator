from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
from PIL import Image

from openxr_operator.backends.local_ollama import OllamaBackend
from openxr_operator.model import ModelError
from openxr_operator.observation import downscale_for_inference


def test_downscale_preserves_source_and_bounds_longest_side(tmp_path: Path) -> None:
    source = tmp_path / "frame.png"
    Image.new("RGB", (1600, 800), (20, 40, 60)).save(source)
    before = source.read_bytes()
    result = downscale_for_inference(source)
    assert source.read_bytes() == before
    with Image.open(result) as image:
        assert image.size == (768, 384)


def test_downscale_does_not_enlarge_and_rejects_non_images(tmp_path: Path) -> None:
    source = tmp_path / "small.png"
    Image.new("RGB", (32, 16)).save(source)
    result = downscale_for_inference(source)
    with Image.open(result) as image:
        assert image.size == (32, 16)
    bad = tmp_path / "not-image.png"
    bad.write_text("not an image")
    with pytest.raises(ValueError, match="valid readable image"):
        downscale_for_inference(bad)


def test_ollama_usage_and_duration_are_retained(tmp_path: Path) -> None:
    image = tmp_path / "frame.png"
    Image.new("RGB", (32, 16)).save(image)
    action = {"action": "finish", "rationale": "done", "summary": "done"}
    usage = {
        "total_duration": 100,
        "load_duration": 10,
        "prompt_eval_count": 20,
        "prompt_eval_duration": 30,
        "eval_count": 4,
        "eval_duration": 40,
    }
    response = httpx.Response(
        200,
        json={
            "message": {"content": json.dumps(action)},
            "model": "qwen-test",
            **usage,
        },
    )

    class Client:
        def post(self, *_args: object, **_kwargs: object) -> httpx.Response:
            return response

    backend = OllamaBackend({"model": "qwen-test"})
    backend._client = Client()  # type: ignore[assignment]
    result = backend.act("system", "task", {}, [image], {"type": "object"})
    assert result.usage == usage
    assert result.duration_ns > 0


def test_ollama_rejects_invalid_usage(tmp_path: Path) -> None:
    image = tmp_path / "frame.png"
    Image.new("RGB", (32, 16)).save(image)
    response = httpx.Response(
        200,
        json={
            "message": {"content": '{"action":"finish","rationale":"x","summary":"x"}'},
            "eval_count": True,
        },
    )

    class Client:
        def post(self, *_args: object, **_kwargs: object) -> httpx.Response:
            return response

    backend = OllamaBackend({"model": "qwen-test"})
    backend._client = Client()  # type: ignore[assignment]
    with pytest.raises(ModelError, match="invalid integer usage"):
        backend.act("system", "task", {}, [image], {"type": "object"})
