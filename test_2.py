import json
import copy

with open('F:\quran_learning_game\quran 4 langauge\QURAN_WORDS_WITH_TRANSLATION_V1.json', 'r', encoding='utf-8') as f:
    j = json.load(f)

all_words = j.get("common_quran_words")

new_list = []
for idx, word in enumerate(all_words):
    new_word = copy.deepcopy(word)
    new_word["id"] = int(10000 + idx)
    new_list.append(new_word)
print(type(new_list))
j["common_quran_words"] = new_list
print(all_words)
with open('F:\quran_learning_game\quran_common_words\WORDS_WITH_TRANSLATION_V2_MAY_25_2026.json', 'w', encoding='utf-8') as f:
    json.dump(fp=f,obj=j, ensure_ascii=False, indent=4)