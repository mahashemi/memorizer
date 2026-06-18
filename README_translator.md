# Document Translator

Watches `input/` for `.docx`, `.html`, and `.htm` files and translates them into
structured JSON files in `output/`, each containing Arabic, English, Farsi, Urdu,
and romanized transliteration.

Runs entirely offline via [Ollama](https://ollama.com).

---

## Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.10+ |
| Ollama | Running locally on port 11434 |
| An Ollama model | e.g. `gemma3:4b` |

### Install Python dependencies

```bash
pip install python-docx beautifulsoup4 langdetect requests
```

### Pull an Ollama model

```bash
ollama pull gemma3:4b       # fast, good quality
ollama pull qwen3:14b       # best quality if you have VRAM
```

---

## How to run

```bash
# Auto-select the best available model
python translator.py

# Force a specific model
python translator.py qwen3:14b
```

The script watches `input/` continuously. Drop files in — they are picked up
and translated automatically. Press **Ctrl+C** to stop.

---

## Input → Output

Place `.docx` or `.html`/`.htm` files in `input/`.

Each file produces `output/<filename>.json`:

```json
{
  "Arabic Section Title": [
    {
      "verse_number": 1,
      "arabic_text":     "...",
      "english_text":    "...",
      "persian_text":    "...",
      "urdu_text":       "...",
      "transliteration": "Bismillahir Rahmanir Raheem"
    }
  ]
}
```

---

## Resume support

If a run is interrupted, re-run the script with the same file in `input/`.
Only verses with missing fields are re-translated — completed verses are skipped.
Resume is **per field**: if only `urdu_text` is empty, only Urdu is re-fetched.

---

## How translation works

```
For each verse
  ├── arabic_text    ─┐
  ├── english_text   ─┤  parallel LLM calls (one per language)
  ├── persian_text   ─┤
  └── urdu_text      ─┘
          │
          └── transliteration  ← sequential, after Arabic is confirmed
```

Each language gets its own dedicated call with an 800-token budget.
This is why all fields are reliably populated — no field shares budget with another.

Transliteration is always romanized Arabic, so it runs after the Arabic text
is confirmed (whether the source was Arabic or had to be translated first).

---

## Project files

| File | Responsibility |
|---|---|
| `translator.py` | Entry point: file watcher, DOCX/HTML orchestration |
| `translator_pipeline.py` | Core translation logic: parallel calls + transliteration |
| `translator_parsers.py` | Document parsing: DOCX and HTML block extraction |
| `translator_prompts.py` | Prompt builders for translation and transliteration |
| `translator_ollama.py` | Ollama HTTP client: model selection and `call_ollama()` |
| `translator_detection.py` | Language detection from source text |
| `translator_storage.py` | JSON load/save and logging setup |
| `translator_config.py` | All constants: paths, model list, field names |

---

## Logs

Debug logs are written to `logs/translator_<timestamp>_<model>.log`.
The console only shows warnings and errors.
