"""
Document parsers: extract (is_heading, text) blocks from .docx and .html files.

Nothing here calls the LLM — parsing is kept strictly separate from translation.
"""
import re

from docx import Document
from bs4 import BeautifulSoup

from translator_config import SKIP_TAGS, BLOCK_TAGS, HEADING_TAGS


# ── Text utilities ────────────────────────────────────────────────────────────

def split_long_text(text: str, max_chars: int) -> list[str]:
    """Split `text` into chunks no longer than `max_chars`, breaking at sentences."""
    if len(text) <= max_chars:
        return [text]

    sentences = re.split(r"(?<=[.!?؟۔।\n])\s+", text)
    chunks: list[str] = []
    current = ""

    for sentence in sentences:
        if len(current) + len(sentence) + 1 <= max_chars:
            current += (" " if current else "") + sentence
        else:
            if current:
                chunks.append(current)
            if len(sentence) > max_chars:
                # Sentence itself is too long — hard-split it
                for i in range(0, len(sentence), max_chars):
                    chunks.append(sentence[i : i + max_chars])
                current = ""
            else:
                current = sentence

    if current:
        chunks.append(current)

    return chunks or [text]


# ── DOCX ──────────────────────────────────────────────────────────────────────

def parse_docx(path) -> list[tuple[bool, str]]:
    """
    Return a list of (is_heading, text) pairs from a .docx file.

    Heading detection uses the paragraph's Word style first, then falls back
    to the length/punctuation heuristic used for HTML.
    """
    doc    = Document(str(path))
    blocks = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        style      = (para.style.name or "").lower()
        is_heading = style.startswith("heading") or _looks_like_heading(text)
        blocks.append((is_heading, text))

    return blocks


def docx_full_text(path) -> str:
    """Return all paragraph text joined into one string (used for language detection)."""
    doc = Document(str(path))
    return " ".join(p.text for p in doc.paragraphs if p.text.strip())


# ── HTML ──────────────────────────────────────────────────────────────────────

def parse_html(path) -> tuple[list[tuple[bool, str]], str, str]:
    """
    Return (blocks, source_lang, default_title) from an HTML file.

    `blocks` is a list of (is_heading, text).
    `source_lang` is taken from the <html lang="…"> attribute (2-char prefix).
    `default_title` is from <title> or the filename stem.
    """
    content = path.read_text(encoding="utf-8", errors="replace")
    soup    = BeautifulSoup(content, "html.parser")

    html_tag = soup.find("html")
    lang = "en"
    if html_tag and html_tag.get("lang"):
        lang = str(html_tag["lang"])[:2].lower()

    title_el      = soup.find("title")
    default_title = (title_el.text.strip()
                     if title_el and title_el.text.strip()
                     else path.stem)

    return _extract_blocks(soup), lang, default_title


def _extract_blocks(soup) -> list[tuple[bool, str]]:
    """
    Extract leaf block-level elements in document order.

    Skips container elements whose children will be visited individually,
    and skips elements inside non-content tags (script, style, etc.).
    """
    blocks = []
    for el in soup.find_all(BLOCK_TAGS):
        if el.find(BLOCK_TAGS):
            continue  # container — leaf children handle this text
        if el.parent and el.parent.name in SKIP_TAGS:
            continue
        text = re.sub(r"\s+", " ", el.get_text(separator=" ", strip=True)).strip()
        if len(text) < 2:
            continue
        blocks.append((el.name in HEADING_TAGS, text))

    return blocks


# ── Shared heuristic ──────────────────────────────────────────────────────────

def _looks_like_heading(text: str) -> bool:
    """
    True when the text is short enough and lacks sentence-ending punctuation.
    Used as a fallback when Word style names are unavailable (plain HTML).
    """
    t = text.strip()
    if not t or len(t) > 120:
        return False
    # Longer lines ending in sentence punctuation are content, not headings
    if re.search(r"[.،؟!]\s*$", t) and len(t) > 40:
        return False
    return True
