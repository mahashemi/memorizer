"""
Translation pipeline.

Core design
-----------
Each language is fetched with its own focused LLM call rather than asking
for all five fields in a single JSON-format call. Benefits:

  * Every call gets a token budget sized to the source text (see _budget()),
    so no field is ever clipped regardless of passage length.
  * Focused XML prompts → fewer empty or preamble-contaminated responses.
  * The four language calls (ar/en/fa/ur) run in parallel threads, so
    wall-clock time is roughly equal to the slowest single call.
  * Transliteration runs *after* Arabic is confirmed (sequential), because
    it is romanized Arabic — not a translation of the source text.
  * Resume is per-field: re-running over an existing output file only
    fills in whichever fields are still empty.
"""
from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

from translator_config import (
    LANG_FIELDS, ALL_OUTPUT_FIELDS, MAX_BLOCK_CHARS,
    TOKEN_BUDGET_MIN, TOKEN_BUDGET_MAX,
)
from translator_ollama import call_ollama
from translator_prompts import translation_prompt, transliteration_prompt
from translator_parsers import split_long_text

logger = logging.getLogger("translator")


# ── Token budget ──────────────────────────────────────────────────────────────

_EXPANSION = {
    "en":              1.8,
    "fa":              1.4,
    "ur":              1.4,
    "ar":              1.2,
    "transliteration": 1.5,
}

# Conservative generation speed for timeout calculation (t/s).
# qwen3:14b typically runs 5-8 t/s; 4 gives comfortable headroom.
_TOKENS_PER_SEC = 4


def _src_tokens(text: str) -> float:
    """
    Estimate LLM token count for `text`.

    Arabic/Persian/Urdu ~ 0.7 tok/char  (short words, rich morphology)
    Latin               ~ 0.25 tok/char (BPE merges long Latin words)
    Other               ~ 0.4 tok/char
    """
    arab  = sum(1 for c in text if "؀" <= c <= "ۿ")
    latin = sum(1 for c in text if c.isascii() and c.isalpha())
    other = max(0, len(text) - arab - latin)
    return arab * 0.7 + latin * 0.25 + other * 0.4


def _budget(src_tok: float, target: str) -> int:
    """Output token budget for `target`, clamped to config bounds."""
    ratio = _EXPANSION.get(target, 1.8)
    raw   = int(src_tok * ratio) + 50   # +50 for XML wrapper overhead
    return max(TOKEN_BUDGET_MIN, min(raw, TOKEN_BUDGET_MAX))


def _timeout(budget: int, queue_depth: int) -> int:
    """
    Request timeout that accounts for Ollama's serial queue.

    Ollama processes one request at a time, so with `queue_depth` parallel
    calls in flight each call may wait for all others before starting.
    Clamped to [60, 600] seconds.
    """
    single = int(budget / _TOKENS_PER_SEC) + 20
    return max(60, min(single * queue_depth, 600))


# ── Completeness check ────────────────────────────────────────────────────────

def is_verse_complete(verse: dict) -> bool:
    """True when every required output field is non-empty."""
    return all(str(verse.get(f, "")).strip() for f in ALL_OUTPUT_FIELDS)


# ── Core verse translator ─────────────────────────────────────────────────────

def translate_verse(
    text: str,
    source_lang: str,
    model: str,
    existing: dict | None = None,
    label: str = "",
) -> dict:
    """
    Return a fully-populated verse dict for `text`.

    Steps
    -----
    1. Copy already-complete fields from `existing` (per-field resume).
    2. Populate the source-language field directly from `text` — no API call.
    3. Fetch remaining language fields in parallel, each with a budget sized
       to the source text so no translation is ever truncated.
    4. Fetch transliteration sequentially, once Arabic is confirmed.

    Parameters
    ----------
    text        : source text to translate
    source_lang : ISO code of the source text ('ar', 'en', 'fa', 'ur')
    model       : Ollama model name
    existing    : previously saved verse dict; non-empty fields are skipped
    label       : context string prepended to every log line, e.g.
                  "[3/11 | v3 | سورة البقرة]"
    """
    if not text.strip():
        return _empty_verse()

    pfx           = f"{label} " if label else ""
    result: dict  = dict(existing) if existing else {}
    is_qwen       = "qwen3" in model
    src_tok_est   = _src_tokens(text)

    # ── Steps 1 & 2: determine what still needs fetching ─────────────────────
    to_fetch: list[tuple[str, str]] = []

    for lang, field in LANG_FIELDS.items():
        if str(result.get(field, "")).strip():
            continue
        if lang == source_lang:
            result[field] = text
        else:
            to_fetch.append((lang, field))

    logger.debug(
        "%ssrc=%s %dch≈%dtok | fetching: %s",
        pfx, source_lang, len(text), int(src_tok_est),
        ", ".join(f"{l}" for l, _ in to_fetch) or "nothing",
    )

    # ── Step 3: parallel translation calls ───────────────────────────────────
    if to_fetch:
        budgets = {lang: _budget(src_tok_est, lang) for lang, _ in to_fetch}
        timeout = _timeout(max(budgets.values()), queue_depth=len(to_fetch))

        def _fetch_one(lang_field: tuple[str, str]) -> tuple[str, str]:
            lang, field = lang_field
            prompt = translation_prompt(text, source_lang, lang, is_qwen)
            tokens = budgets[lang]
            value  = call_ollama(model, prompt, max_tokens=tokens, timeout=timeout)
            logger.debug(
                "%stgt=%s | budget=%dtok | timeout=%ds | got=%dch",
                pfx, lang, tokens, timeout, len(value),
            )
            return field, value

        with ThreadPoolExecutor(max_workers=len(to_fetch)) as pool:
            futures = {pool.submit(_fetch_one, lf): lf for lf in to_fetch}
            for fut in as_completed(futures):
                field, value = fut.result()
                result[field] = value

    # ── Step 4: transliteration (sequential — depends on Arabic) ─────────────
    if not str(result.get("transliteration", "")).strip():
        arabic = result.get("arabic_text", "")
        if arabic:
            ar_tok  = _src_tokens(arabic)
            tokens  = _budget(ar_tok, "transliteration")
            timeout = _timeout(tokens, queue_depth=1)
            prompt  = transliteration_prompt(arabic, is_qwen)
            result["transliteration"] = call_ollama(
                model, prompt, max_tokens=tokens, timeout=timeout
            )
            logger.debug(
                "%stranslit | src=ar %dch≈%dtok | budget=%dtok | timeout=%ds | got=%dch",
                pfx, len(arabic), int(ar_tok),
                tokens, timeout, len(result["transliteration"]),
            )

    return result


# ── Long-text wrapper ─────────────────────────────────────────────────────────

def translate_block(
    text: str,
    source_lang: str,
    model: str,
    existing: dict | None = None,
    label: str = "",
) -> dict:
    """
    Translate a text block, splitting it if it exceeds MAX_BLOCK_CHARS.

    Single-chunk texts get per-field resume support via `existing`.
    Multi-chunk texts are translated fresh and merged by concatenation.
    """
    chunks = split_long_text(text, MAX_BLOCK_CHARS)

    if len(chunks) == 1:
        return translate_verse(text, source_lang, model, existing, label)

    merged: dict[str, list[str]] = {f: [] for f in ALL_OUTPUT_FIELDS}
    for i, chunk in enumerate(chunks):
        chunk_label = f"{label}[chunk {i+1}/{len(chunks)}]" if label else f"[chunk {i+1}/{len(chunks)}]"
        r = translate_verse(chunk, source_lang, model, label=chunk_label)
        for f in ALL_OUTPUT_FIELDS:
            merged[f].append(str(r.get(f, "")))

    return {f: " ".join(parts).strip() for f, parts in merged.items()}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _empty_verse() -> dict:
    return {f: "" for f in ALL_OUTPUT_FIELDS}
