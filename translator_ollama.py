"""Ollama HTTP client: model discovery, selection, and text generation."""
from __future__ import annotations

import re
import time
import logging

import requests

from translator_config import OLLAMA_URL, MODEL_PREFERENCE

logger = logging.getLogger("translator")


# ── Model discovery ───────────────────────────────────────────────────────────

def get_available_models() -> list[str]:
    try:
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        return [m["name"] for m in r.json().get("models", [])]
    except Exception:
        return []


def _model_responds(name: str) -> bool:
    try:
        r = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={"model": name, "prompt": "Hi", "stream": False,
                  "options": {"num_predict": 5}},
            timeout=30,
        )
        return bool(r.json().get("response", "").strip())
    except Exception:
        return False


def pick_model(available: list[str]) -> str | None:
    """Return the first working model from the preference list, then any available."""
    candidates = [m for m in MODEL_PREFERENCE if m in available] + [
        m for m in available if m not in MODEL_PREFERENCE
    ]
    for m in candidates:
        print(f"  Testing {m}...", end="", flush=True)
        if _model_responds(m):
            print(" OK")
            return m
        print(" no blob / failed, skipping")
    return None


# ── Text generation ───────────────────────────────────────────────────────────

def call_ollama(
    model: str,
    prompt: str,
    max_tokens: int = 800,
    timeout: int = 180,
) -> str:
    """
    Send a single generation request to Ollama and return plain text.

    - Strips <think>…</think> blocks emitted by reasoning models (qwen3, deepseek-r1).
    - Retries once on network or parse failure.
    - Returns empty string if both attempts fail.
    """
    is_qwen = "qwen3" in model
    payload: dict = {
        "model":   model,
        "prompt":  prompt,
        "stream":  False,
        "options": {"temperature": 0.1, "num_predict": max_tokens},
    }
    if is_qwen:
        payload["think"] = False

    t0 = time.time()
    for attempt in (1, 2):
        try:
            r = requests.post(f"{OLLAMA_URL}/api/generate", json=payload, timeout=timeout)
            r.raise_for_status()
            data = r.json()
            raw  = data.get("response", "")

            elapsed    = time.time() - t0
            eval_count = data.get("eval_count", 0)
            eval_ns    = data.get("eval_duration", 1) or 1
            tps        = eval_count / (eval_ns / 1e9)
            logger.debug(
                "ollama | %.1fs | %d tok | %.1f t/s | attempt=%d | prompt=%d ch",
                elapsed, eval_count, tps, attempt, len(prompt),
            )

            return re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()

        except Exception as exc:
            logger.warning("ollama attempt %d failed: %s", attempt, exc)
            if attempt < 2:
                time.sleep(2)

    logger.error("ollama: both attempts failed for model=%s prompt_len=%d", model, len(prompt))
    return ""
