"""
Prompt builders for translation and transliteration.

All prompts use XML sections to give every model — including smaller local
ones — unambiguous structure:

  <role>        who the model is
  <task>        what it must do
  <source>      the exact text to translate (clearly delimited)
  <output_rules> hard constraints on the response format

Benefits over flat prompts:
  - Source text is unambiguously delimited; the model cannot confuse it
    with instructions even when it contains punctuation or numbers.
  - XML tags act as semantic anchors that instruction-tuned models are
    trained to respect.
  - Rules are an itemised list, not a sentence, which reduces drift.

Qwen3 receives a /no_think prefix so it skips chain-of-thought output.
All other models receive identical XML content without the prefix.
"""
from translator_config import LANG_NAMES


def translation_prompt(
    text: str,
    source_lang: str,
    target_lang: str,
    is_qwen: bool,
) -> str:
    """XML-structured prompt requesting a single-language translation."""
    src    = LANG_NAMES.get(source_lang, source_lang)
    tgt    = LANG_NAMES.get(target_lang, target_lang)
    prefix = "/no_think\n" if is_qwen else ""
    return (
        f"{prefix}"
        "<role>\n"
        "Professional Islamic scholar and translator specialising in "
        "Quranic, supplication, and Islamic textual traditions.\n"
        "</role>\n\n"
        "<task>\n"
        f"Translate the {src} text inside <source> into {tgt}.\n"
        "</task>\n\n"
        "<source>\n"
        f"{text}\n"
        "</source>\n\n"
        "<output_rules>\n"
        f"- Return ONLY the {tgt} translation\n"
        "- Do not repeat or quote the original text\n"
        "- Do not add labels, headings, notes, or commentary\n"
        "- Preserve Islamic terminology, names, and proper nouns accurately\n"
        "</output_rules>"
    )


def transliteration_prompt(arabic: str, is_qwen: bool) -> str:
    """
    XML-structured prompt requesting romanized pronunciation of Arabic text.

    Transliteration is always derived from the Arabic — not from the source
    document language — so this prompt is called after Arabic is confirmed.
    """
    prefix = "/no_think\n" if is_qwen else ""
    return (
        f"{prefix}"
        "<role>\n"
        "Professional Arabic phonetics expert specialising in the romanization "
        "of Quranic and Islamic supplication texts.\n"
        "</role>\n\n"
        "<task>\n"
        "Romanize the Arabic text inside <source> into an English pronunciation guide.\n"
        "</task>\n\n"
        "<source>\n"
        f"{arabic}\n"
        "</source>\n\n"
        "<output_rules>\n"
        "- Return ONLY the romanized (Latin-script) pronunciation\n"
        "- Do not include Arabic script, labels, or notes\n"
        "- Follow the style: Bismillahir Rahmanir Raheem\n"
        "- Separate words with spaces; use hyphens only for compound names\n"
        "</output_rules>"
    )
