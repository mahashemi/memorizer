import re
import shutil
from pathlib import Path

src = Path(r"F:\Seyed_Mohammad_Abuzar_Hashemi_Projects\audio_files\audio\verse_by_verse_arabic")
dst = Path(r"F:\Seyed_Mohammad_Abuzar_Hashemi_Projects\suno_bark\quran_audio\al_quran_verse_by_verse")

copied = 0
skipped = 0

for f in sorted(src.glob("*.mp3")):
    m = re.fullmatch(r"(\d{3})(\d{3})", f.stem)
    if not m:
        print(f"Skipped (unexpected name): {f.name}")
        skipped += 1
        continue

    sura, verse = m.group(1), m.group(2)
    sura_dir = dst / f"chapter_{sura}"
    sura_dir.mkdir(exist_ok=True)

    dest = sura_dir / f"verse_{verse}_arabic.mp3"
    shutil.copy2(f, dest)
    copied += 1

print(f"Done. Copied: {copied}, Skipped: {skipped}")
