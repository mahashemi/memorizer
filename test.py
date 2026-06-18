import json
import copy
import pandas as pd

with open('F:\quran_learning_game\quran_common_words\WORDS_WITH_TRANSLATION_V2_MAY_25_2026.json', 'r', encoding='utf-8') as f:
    j = json.load(f)

all_words = j.get("common_quran_words")

df = pd.DataFrame(all_words)

df.to_csv('quran_words.csv', index=False, encoding='utf-8')