"""Central configuration: paths, model preferences, and field constants."""
from pathlib import Path

# ── Filesystem paths ──────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent
INPUT_DIR  = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"
LOG_DIR    = BASE_DIR / "logs"

# ── Ollama ────────────────────────────────────────────────────────────────────
OLLAMA_URL = "http://localhost:11434"

# Tried in order; first working model wins
MODEL_PREFERENCE = [
    "qwen3.5:9b",
    "translategemma:4b",
    "qwen3:14b",
    "gemma3:4b",
    "gemma3:12b",
    "deepseek-r1:14b",
    "deepseek-r1:8b",
    "gemma3:1b",
]

# ── Language / field mappings ─────────────────────────────────────────────────
# ISO code → JSON output field name
LANG_FIELDS: dict[str, str] = {
    "ar": "arabic_text",
    "en": "english_text",
    "fa": "persian_text",
    "ur": "urdu_text",
}

# ISO code → human-readable name used in prompts
LANG_NAMES: dict[str, str] = {
    "ar": "Arabic",
    "en": "English",
    "fa": "Farsi (Persian)",
    "ur": "Urdu",
}

# Every field that must be present for a verse to be considered complete
ALL_OUTPUT_FIELDS = [
    "arabic_text",
    "english_text",
    "persian_text",
    "urdu_text",
    "transliteration",
]

# ── HTML extraction ───────────────────────────────────────────────────────────
SKIP_TAGS    = {"script", "style", "code", "pre", "textarea", "meta", "link"}
BLOCK_TAGS   = ["p", "div", "li", "td", "th", "blockquote",
                "h1", "h2", "h3", "h4", "h5", "h6"]
HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
MAX_BLOCK_CHARS = 1200

# ── Runtime ───────────────────────────────────────────────────────────────────
PARTIAL_SAVE_INTERVAL = 1   # save after every N newly translated verses

# ── Dynamic token budget bounds ───────────────────────────────────────────────
# Output tokens are sized at runtime from the source text length.
# These clamp the result so very short verses don't under-allocate and
# very long passages don't exceed what Ollama can handle in one shot.
TOKEN_BUDGET_MIN = 150
TOKEN_BUDGET_MAX = 2048
