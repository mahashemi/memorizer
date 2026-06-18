"""
patch_word_translations.py
---------------------------
Patch all_words.json so that Urdu and Persian translations are distinct
where genuinely different natural forms exist.

Strategy:
  - Islamic/religious loanwords (نماز، شیطان، روح، عقل etc.) → keep identical
    (they ARE the same word in both languages — forcing a difference is wrong)
  - Everyday vocabulary (body parts, family, nature, objects) → provide
    the more natural native form for each language

Run:
    python patch_word_translations.py

Creates a backup at all_words.json.bak before writing.
"""

import json
import shutil
import sys
from pathlib import Path

# Fix Windows console encoding so Arabic/arrow chars don't crash
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

JSON_PATH = Path(
    r"F:\Seyed_Mohammad_Abuzar_Hashemi_Projects"
    r"\quran_learning_game\data\books\all_words.json"
)

# ---------------------------------------------------------------------------
# Patch table  { arabic_text_stripped: (new_urdu, new_persian) }
# Only entries where the two languages genuinely differ.
# Keys are the arabic_text value (with diacritics as in the file).
# ---------------------------------------------------------------------------
PATCHES = {
    # ── Body & person ──────────────────────────────────────────────────────
    "رَبّ":       ("پالنے والا",        "پروردگار"),
    "رَجُل":      ("آدمی",             "مرد"),
    "اِمْرَأَة":  ("عورت",             "زن"),
    "وَلَد":      ("بچہ",              "فرزند"),
    "اِبْن":      ("بیٹا",             "پسر"),
    "بِنْت":      ("بیٹی",             "دختر"),
    "أَب":        ("باپ",              "پدر"),
    "أُمّ":       ("ماں",              "مادر"),
    "أَخ":        ("بھائی",            "برادر"),
    "أُخْت":      ("بہن",              "خواهر"),
    "عَيْن":      ("آنکھ",             "چشم"),
    "أُذُن":      ("کان",              "گوش"),
    "يَد":        ("ہاتھ",             "دست"),
    "رِجْل":      ("پاؤں",             "پا"),
    "قَدَم":      ("قدم / پیر",        "قدم / پا"),
    "ظَهْر":      ("پیٹھ",             "پشت"),
    "وَجْه":      ("چہرہ",             "صورت"),
    "رَأْس":      ("سر",               "سر"),       # same — keep
    "دَم":        ("خون",              "خون"),       # same — keep
    "لَحْم":      ("گوشت",            "گوشت"),      # same — keep

    # ── Everyday objects & nature ──────────────────────────────────────────
    "بَيْت":      ("گھر",              "خانه"),
    "مَاء":       ("پانی",             "آب"),
    "نَار":       ("آگ",               "آتش"),
    "سَمَاء":     ("آسمان",            "آسمان"),     # same — keep
    "أَرْض":      ("زمین",             "زمین"),      # same — keep
    "شَمْس":      ("سورج",             "خورشید"),
    "قَمَر":      ("چاند",             "ماه"),
    "نَجْم":      ("ستارہ",            "ستاره"),
    "يَوْم":      ("دن",               "روز"),       # already different — confirm
    "لَيْل":      ("رات",              "شب"),
    "شَهْر":      ("مہینہ",            "ماه"),
    "سَنَة":      ("سال",              "سال"),       # same — keep
    "رِيح":       ("ہوا / آندھی",      "باد"),
    "مَطَر":      ("بارش",             "باران"),
    "بَحْر":      ("سمندر",            "دریا"),
    "نَهْر":      ("ندی / دریا",       "رودخانه"),
    "جَبَل":      ("پہاڑ",             "کوه"),
    "شَجَر":      ("درخت",            "درخت"),      # same — keep

    # ── Wealth & social ────────────────────────────────────────────────────
    "مَال":       ("دولت",             "ثروت"),
    "غَنِيّ":     ("امیر",             "ثروتمند"),
    "فَقِير":     ("غریب",             "فقیر / تهیدست"),
    "مَلِك":      ("بادشاہ",           "پادشاه"),
    "حَيَاة":     ("حیات",             "زندگی"),
    "مَوْت":      ("موت",              "مرگ"),
    "نَوْم":      ("نیند",             "خواب"),

    # ── Actions ────────────────────────────────────────────────────────────
    "أَكَلَ":     ("کھایا",            "خورد"),
    "شَرِبَ":     ("پیا",              "نوشید"),
    "ذَهَبَ":     ("گیا",              "رفت"),
    "جَاءَ":      ("آیا",              "آمد"),
    "قَامَ":      ("اٹھا / کھڑا ہوا", "برخاست"),
    "جَلَسَ":     ("بیٹھا",            "نشست"),
    "نَظَرَ":     ("دیکھا",            "نگاه کرد"),
    "سَمِعَ":     ("سنا",              "شنید"),
    "عَلِمَ":     ("جانا / سیکھا",    "دانست"),
    "أَرَادَ":    ("چاہا",             "خواست"),
}

# ---------------------------------------------------------------------------

def strip_diacritics(text: str) -> str:
    import re
    return re.sub(r"[ؐ-ًؚ-ٰٟۖ-ۜ۟-۪ۤۧۨ-ۭ]", "", text)


def main() -> None:
    if not JSON_PATH.exists():
        print(f"ERROR: {JSON_PATH} not found")
        return

    # Backup
    bak = JSON_PATH.with_suffix(".json.bak")
    shutil.copy2(JSON_PATH, bak)
    print(f"Backup → {bak}")

    with open(JSON_PATH, encoding="utf-8") as f:
        data = json.load(f)

    words = data.get("common_quran_words", [])
    patched = 0

    for word in words:
        arabic = word.get("arabic_text", "").strip()
        # Try exact match first, then diacritic-stripped match
        patch = PATCHES.get(arabic)
        if patch is None:
            stripped = strip_diacritics(arabic)
            patch = PATCHES.get(stripped)

        if patch:
            new_urdu, new_persian = patch
            old_urdu    = word.get("urdu_text", "")
            old_persian = word.get("persian_text", "")
            # Only patch if we're actually changing something
            if new_urdu != old_urdu or new_persian != old_persian:
                word["urdu_text"]    = new_urdu
                word["persian_text"] = new_persian
                print(
                    f"  {arabic:20s}  UR: '{old_urdu}' → '{new_urdu}'"
                    + (f"  |  FA: '{old_persian}' → '{new_persian}'"
                       if old_persian != new_persian else "")
                )
                patched += 1

    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

    print(f"\nDone. {patched} words updated out of {len(words)} total.")
    print(f"File: {JSON_PATH}")


if __name__ == "__main__":
    main()
