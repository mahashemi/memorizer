"""Language detection for document source text."""
from langdetect import detect, LangDetectException

# langdetect uses some non-standard codes; normalise them
_NORMALISE = {"prs": "fa", "per": "fa", "ara": "ar", "urd": "ur", "eng": "en"}

# Characters that appear in Urdu but not in standard Arabic
_URDU_MARKERS = set("ٹڈڑژگکیے")


def detect_lang(text: str) -> str:
    """
    Return an ISO 639-1 code ('ar', 'en', 'fa', 'ur') for the dominant
    language in `text`.

    Arabic-script languages are distinguished by character frequency
    (faster and more reliable than langdetect for short snippets).
    Latin-script languages fall back to the langdetect library.
    """
    arabic_script = sum(1 for c in text if "؀" <= c <= "ۿ")
    latin_chars   = sum(1 for c in text if c.isascii() and c.isalpha())

    if arabic_script > latin_chars:
        urdu_count = sum(1 for c in text if c in _URDU_MARKERS)
        return "ur" if urdu_count > arabic_script * 0.05 else "ar"

    try:
        code = detect(text[:800])
        return _NORMALISE.get(code, code if code in ("en", "fa", "ar", "ur") else "en")
    except LangDetectException:
        return "en"
