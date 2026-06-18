"""
Quran Learning Game — Document Translator
==========================================
Watches input/ for .docx / .html / .htm files and translates each one
into a JSON file in output/ containing all four languages plus transliteration.

Usage
-----
    python translator.py                 # auto-select best available model
    python translator.py qwen3:14b       # force a specific model

Output format (output/<filename>.json)
--------------------------------------
{
  "Arabic Section Title": [
    {
      "verse_number": 1,
      "arabic_text":     "...",
      "english_text":    "...",
      "persian_text":    "...",
      "urdu_text":       "...",
      "transliteration": "..."
    },
    ...
  ],
  ...
}
"""
from __future__ import annotations

import sys
import time
import logging
from pathlib import Path

from translator_config  import INPUT_DIR, OUTPUT_DIR, LANG_FIELDS, PARTIAL_SAVE_INTERVAL
from translator_detection import detect_lang
from translator_ollama  import get_available_models, pick_model
from translator_parsers import parse_docx, docx_full_text, parse_html
from translator_pipeline import translate_verse, translate_block, is_verse_complete
from translator_storage  import (
    setup_logging, load_output, save_output,
    load_section_map, save_section_map,
)

logger = logging.getLogger("translator")

# Fixed Arabic label used when the document has no explicit heading
_DEFAULT_SECTION = "الرئيسية"


def _section_key(heading: str, source_lang: str, cache: dict) -> str | None:
    """
    Return a stable Arabic JSON section key without an LLM call, or None
    when a translation is needed (non-Arabic source, not yet cached).

    Callers must handle None by calling translate_verse themselves and
    caching the result via  cache[heading] = key.

    Rules:
    1. "Main" / implicit section → fixed Arabic label
    2. Already cached            → return cached key
    3. Arabic source             → heading IS the Arabic key
    4. Other                     → return None (caller must translate)
    """
    if heading in ("Main", _DEFAULT_SECTION):
        cache["Main"] = _DEFAULT_SECTION
        return _DEFAULT_SECTION
    if heading in cache:
        return cache[heading]
    if source_lang == "ar":
        cache[heading] = heading
        return heading
    return None  # caller must translate once and cache the result


# ── DOCX processor ────────────────────────────────────────────────────────────

def process_docx(src: Path, model: str, out_path: Path) -> dict:
    existing     = load_output(out_path)
    source_lang  = detect_lang(docx_full_text(src))
    blocks       = parse_docx(src)
    section_map  = load_section_map(out_path)

    # Group blocks into {heading: [paragraph, ...]} sections
    sections: dict[str, list[str]] = {}
    current = "Main"
    for is_heading, text in blocks:
        if is_heading:
            current = text
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(text)

    sections = {k: v for k, v in sections.items() if v}
    total    = sum(len(v) for v in sections.values())

    print(f"  Source lang : {source_lang.upper()}")
    print(f"  Sections    : {len(sections)}  |  Paragraphs : {total}")
    logger.info("docx | src=%s | lang=%s | sections=%d | paras=%d",
                src.name, source_lang, len(sections), total)

    output    = {k: list(v) for k, v in existing.items()}
    done      = 0
    new_count = 0

    for heading, paragraphs in sections.items():
        out_key = _section_key(heading, source_lang, section_map)
        if out_key is None:
            r = translate_verse(heading, source_lang, model)
            out_key = r.get("arabic_text", "").strip() or heading
            section_map[heading] = out_key
        save_section_map(section_map, out_path)
        section  = output.setdefault(out_key, [])
        ch_short = out_key[:45]

        for idx, para_text in enumerate(paragraphs):
            done += 1
            verse_num      = idx + 1
            existing_verse = section[idx] if idx < len(section) else {}
            label          = f"[{done}/{total} | v{verse_num}/{len(paragraphs)} | {ch_short}]"

            if is_verse_complete(existing_verse):
                print(f"  {label} skipped (complete)", flush=True)
                logger.debug("%s skipped (complete)", label)
                continue

            print(f"  {label} translating ...", end="", flush=True)
            logger.info("%s starting | src=%s | chars=%d",
                        label, source_lang, len(para_text))
            t0     = time.time()
            result = translate_block(para_text, source_lang, model, existing_verse, label)
            elapsed = time.time() - t0
            print(f" {elapsed:.1f}s", flush=True)
            logger.info("%s done | %.1fs", label, elapsed)

            verse = _build_verse(idx + 1, result)
            if idx < len(section):
                section[idx] = verse
            else:
                section.append(verse)

            new_count += 1
            if new_count % PARTIAL_SAVE_INTERVAL == 0:
                save_output(output, out_path)
                print(f"\n  [partial save — {new_count} new translations]", flush=True)

    return output


# ── HTML processor ────────────────────────────────────────────────────────────

def process_html(src: Path, model: str, out_path: Path) -> dict:
    existing              = load_output(out_path)
    blocks, lang, default_title = parse_html(src)

    # Fall back to character-based detection if <html lang="…"> is absent/unknown
    source_lang = lang if lang in LANG_FIELDS else detect_lang(
        " ".join(t for _, t in blocks[:10])
    )

    total = len(blocks)
    print(f"  Source lang : {source_lang.upper()}")
    print(f"  Blocks      : {total}")
    logger.info("html | src=%s | lang=%s | blocks=%d", src.name, source_lang, total)

    section_map = load_section_map(out_path)
    output      = {k: list(v) for k, v in existing.items()}
    current_key = default_title
    output.setdefault(current_key, [])
    section_idx: dict[str, int] = {}  # tracks the next verse index per section
    new_count = 0

    for i, (is_heading, text) in enumerate(blocks):
        # Headings: determine the stable section key first (no LLM if cached /
        # Arabic source), then store the heading as verse 1 of its section.
        pre_result: dict | None = None
        if is_heading and len(text) < 150:
            new_key = _section_key(text, source_lang, section_map)
            if new_key is None:
                # Non-Arabic, first encounter: translate once for both the
                # stable section key AND the heading verse content.
                print(f"  [b{i+1}/{total}] heading ...", end="", flush=True)
                t0 = time.time()
                pre_result = translate_verse(text, source_lang, model)
                print(f" {time.time() - t0:.1f}s", flush=True)
                new_key = pre_result.get("arabic_text", "").strip() or text
                section_map[text] = new_key
            save_section_map(section_map, out_path)
            output.setdefault(new_key, [])
            current_key = new_key

        idx      = section_idx.get(current_key, 0)
        section_idx[current_key] = idx + 1
        section  = output[current_key]
        verse_num      = idx + 1
        ch_short       = current_key[:45]
        existing_verse = section[idx] if idx < len(section) else {}
        label          = f"[b{i+1}/{total} | v{verse_num} | {ch_short}]"

        if is_verse_complete(existing_verse):
            print(f"  {label} skipped (complete)", flush=True)
            logger.debug("%s skipped (complete)", label)
            continue

        if pre_result is not None:
            result  = pre_result
            elapsed = 0.0
        else:
            print(f"  {label} translating ...", end="", flush=True)
            logger.info("%s starting | src=%s | chars=%d",
                        label, source_lang, len(text))
            t0      = time.time()
            result  = translate_block(text, source_lang, model, existing_verse, label)
            elapsed = time.time() - t0
            print(f" {elapsed:.1f}s", flush=True)
            logger.info("%s done | %.1fs", label, elapsed)

        verse = _build_verse(idx + 1, result)
        if idx < len(section):
            section[idx] = verse
        else:
            section.append(verse)

        new_count += 1
        if new_count % PARTIAL_SAVE_INTERVAL == 0:
            save_output(output, out_path)
            print(f"\n  [partial save — {new_count} new translations]", flush=True)

    return {k: v for k, v in output.items() if v}


# ── File dispatcher ───────────────────────────────────────────────────────────

def process_file(filepath: Path, model: str) -> None:
    out_path = OUTPUT_DIR / (filepath.stem + ".json")

    print(f"\n{'=' * 55}")
    print(f"  FILE : {filepath.name}")

    existing = load_output(out_path)
    if existing:
        n_complete = sum(
            1 for s in existing.values()
            for v in s if isinstance(v, dict) and is_verse_complete(v)
        )
        print(f"  Resuming: {n_complete} verses already complete")

    start = time.time()
    try:
        ext = filepath.suffix.lower()
        if ext == ".docx":
            output = process_docx(filepath, model, out_path)
        elif ext in (".html", ".htm"):
            output = process_html(filepath, model, out_path)
        else:
            print(f"  Skipped — unsupported format: {ext}")
            return

        save_output(output, out_path)
        elapsed = time.time() - start
        print(f"  [OK] output/{out_path.name}  ({elapsed:.1f}s)")
        logger.info("file done | %s | %.1fs", filepath.name, elapsed)

    except Exception as exc:
        import traceback
        print(f"  ERROR: {exc}")
        traceback.print_exc()
        logger.exception("file failed: %s", filepath.name)


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    forced_model = sys.argv[1] if len(sys.argv) > 1 else None

    print("=" * 55)
    print("  Document Translator — Powered by Ollama")
    print("  Output: JSON with all languages + transliteration")
    print("=" * 55)

    INPUT_DIR.mkdir(exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    available = get_available_models()
    if not available:
        print("\nERROR: Ollama is not running. Start it with: ollama serve")
        sys.exit(1)

    if forced_model and forced_model in available:
        model = forced_model
    else:
        if forced_model:
            print(f"  Model '{forced_model}' not available — auto-selecting.")
        model = pick_model(available)

    if not model:
        print("\nERROR: No working model found. Pull one with: ollama pull gemma3:4b")
        sys.exit(1)

    setup_logging(model)

    print(f"\nAvailable : {', '.join(available)}")
    print(f"Model     : {model}")
    print(f"Input     : {INPUT_DIR}")
    print(f"Output    : {OUTPUT_DIR}  (*.json)")
    print(f"\nWatching for .docx / .html / .htm ... (Ctrl+C to stop)\n")
    logger.info("Watcher started | model=%s", model)

    processed: set[Path] = set()
    try:
        while True:
            current = (set(INPUT_DIR.glob("*.docx"))
                       | set(INPUT_DIR.glob("*.html"))
                       | set(INPUT_DIR.glob("*.htm")))
            for f in sorted(current - processed):
                process_file(f, model)
                processed.add(f)
            processed &= current  # forget files that were removed
            time.sleep(2)
    except KeyboardInterrupt:
        print("\n\nTranslator stopped.")


# ── Shared builder ────────────────────────────────────────────────────────────

def _build_verse(verse_number: int, result: dict) -> dict:
    """Pack translation results into the canonical verse dict."""
    return {
        "verse_number":    verse_number,
        "arabic_text":     result.get("arabic_text",     ""),
        "english_text":    result.get("english_text",    ""),
        "persian_text":    result.get("persian_text",    ""),
        "urdu_text":       result.get("urdu_text",        ""),
        "transliteration": result.get("transliteration", ""),
    }


if __name__ == "__main__":
    main()
