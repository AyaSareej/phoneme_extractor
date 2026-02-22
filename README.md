# Phoneme Extractor (Expected Pronunciation)

Python module to convert reference English text into:
- normalized token transcript
- ARPAbet phoneme sequence (with stress separated)
- alignment-ready artifacts (.lab + global lexicon)

## Setup
```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

Usage
Extract phonemes (JSON)
python -c "from src.extract_phonemes import text_to_phonemes; import json; print(json.dumps(text_to_phonemes('I prefer coffee.'), indent=2))"
Build corpus text + global lexicon
python -m src.build_corpus_text