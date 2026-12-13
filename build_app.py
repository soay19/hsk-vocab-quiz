import json
import os
import re

BASE = r"C:\Users\VA\.gemini\antigravity\scratch\hsk-vocab-quiz"
DATA_DIR = os.path.join(BASE, "data")

def parse_tsv(filename, level_label):
    items = []
    path = os.path.join(DATA_DIR, filename)
    with open(path, encoding="utf-8") as f:
        for idx, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            parts = line.split("\t")
            assert len(parts) == 5, f"Bad row {idx} in {filename}: {line}"
            raw_hanzi, pinyin, meaning, lesson_raw, cat_raw = [p.strip() for p in parts]

            clean_hanzi = raw_hanzi.replace("★", "").strip()
            # Clean text for TTS: take first variant before '|' and remove parenthetical notes
            first_variant = clean_hanzi.split("|")[0].strip()
            speak_text = re.sub(r"[（(][^）)]*[）)]", "", first_variant).strip()

            # Parse lesson list
            if "Khuyết" in lesson_raw:
                lessons = ["Chưa rõ bài"]
                lesson_label = "Chưa rõ bài"
            else:
                lessons = [x.strip() for x in lesson_raw.split(",") if x.strip()]
                prefix = "Phần " if level_label == "HSK 1" else "Bài "
                lesson_label = prefix + ", ".join(lessons)

            # Normalize category
            if "Vượt khung" in cat_raw:
                wtype = "Vượt khung"
            elif "Danh từ riêng" in cat_raw:
                wtype = "Danh từ riêng"
            else:
                wtype = "Chuẩn"

            items.append({
                "id": f"{level_label.replace(' ', '').lower()}_{idx}",
                "level": level_label,
                "hanzi": clean_hanzi,
                "speakText": speak_text,
                "pinyin": pinyin,
                "meaning": meaning,
                "lessons": lessons,
                "lessonLabel": lesson_label,
                "type": wtype,
            })
    return items

hsk1 = parse_tsv("vocab_hsk1.tsv", "HSK 1")
hsk2 = parse_tsv("vocab_hsk2.tsv", "HSK 2")
hsk3 = parse_tsv("vocab_hsk3.tsv", "HSK 3")
all_vocab = hsk1 + hsk2 + hsk3

print(f"Loaded HSK 1: {len(hsk1)}, HSK 2: {len(hsk2)}, HSK 3: {len(hsk3)}, Total: {len(all_vocab)}")

# Build standalone index.html
with open(os.path.join(BASE, "template.html"), encoding="utf-8") as f:
    tpl = f.read()

vocab_json = json.dumps(all_vocab, ensure_ascii=False)
html_out = tpl.replace("/*__VOCAB_JSON__*/[]", vocab_json)

with open(os.path.join(BASE, "index.html"), "w", encoding="utf-8") as f:
    f.write(html_out)

# Export Quizlet-ready tab-separated files
def write_quizlet(items, out_name):
    out_path = os.path.join(BASE, out_name)
    with open(out_path, "w", encoding="utf-8") as f:
        for w in items:
            star = "★ " if w["type"] == "Vượt khung" else ""
            term = f"{star}{w['hanzi']} ({w['pinyin']})"
            defn = f"{w['meaning']} [{w['level']} - {w['lessonLabel']}]"
            f.write(f"{term}\t{defn}\n")
    print(f"Wrote {out_name}: {len(items)} cards")

write_quizlet(hsk1, "quizlet_hsk1.txt")
write_quizlet(hsk2, "quizlet_hsk2.txt")
write_quizlet(hsk3, "quizlet_hsk3.txt")
write_quizlet(all_vocab, "quizlet_all_hsk1_2_3.txt")
print("Done!")
