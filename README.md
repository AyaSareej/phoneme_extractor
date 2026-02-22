# phoneme_extractor (Expected Pronunciation)

Python module to convert **reference English text** into:

- a normalized token transcript
- an ARPAbet phoneme sequence (stress preserved separately)
- alignment-ready artifacts (`.lab` transcripts + global lexicon)

This module builds the **expected pronunciation** side for pronunciation assessment (the produced/audio side comes later).

---

## Repository Structure

```
phoneme_extractor/
  data/
    sentences.txt
    sentences_hard.txt
  resources/
    overrides_lexicon.txt
    join_compounds.txt
    contractions_map.txt
    librispeech-lexicon.txt   (downloaded by script; not committed)
  scripts/
    download_resources.ps1
  src/
    extract_phonemes.py
    batch_test.py
    build_corpus_text.py
    export_for_alignment.py
  requirements.txt
  README.md
```

---

## Requirements

- Python 3.10+ recommended (tested on Python 3.11)
- Windows / macOS / Linux supported

Main libraries:
- `pronouncing` (CMUdict wrapper)
- `g2p-en` (G2P fallback; uses NLTK)

---

## Quickstart (Windows PowerShell)

```powershell
git clone https://github.com/AyaSareej/phoneme_extractor.git
cd phoneme_extractor

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

### 1) Download required resources (LibriSpeech lexicon)

This project **does not commit** `resources/librispeech-lexicon.txt` to keep the repo lightweight.
Run the download script once:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\download_resources.ps1
```

This downloads **`librispeech-lexicon.txt`** from OpenSLR SLR11 into `resources/`.
OpenSLR SLR11 is the canonical source for this lexicon (public domain).

### 2) One-time NLTK download (for `g2p-en`, if needed)

Some setups require downloading NLTK resources once:

```powershell
python -c "import nltk; nltk.download('cmudict'); nltk.download('averaged_perceptron_tagger_eng')"
```

---

## Usage

### 1) Extract phonemes (JSON)

```powershell
python -c "from src.extract_phonemes import text_to_phonemes; import json; print(json.dumps(text_to_phonemes('I prefer coffee.'), indent=2))"
```

### 2) Batch coverage test

```powershell
python -m src.batch_test
```

### 3) Build corpus text + global lexicon (MFA-ready text side)

Reads `data/sentences.txt` and outputs:
- `corpus_text/S01_0001.lab ...`
- `lexicon/lexicon_global.txt`
- `corpus_text/metadata.csv`

```powershell
python -m src.build_corpus_text
```

---

## Pronunciation Lookup Strategy (What the code uses)

Lookup priority for each token:

1) `resources/overrides_lexicon.txt` (manual stable pronunciations)
2) `resources/librispeech-lexicon.txt` (downloaded via script)
3) CMUdict via `pronouncing`
4) G2P fallback via `g2p-en`

Token normalization is deterministic (lowercase, apostrophes, dash normalization, hyphen split + join exceptions, contraction expansion).

---

## Notes for Alignment Teammates

- `.lab` transcript tokens must match lexicon tokens exactly (same normalization).
- Global lexicon entries are `word<TAB>PHONES...` (stress-free phones).
- Special cases (Wi‑Fi, technical terms) should be handled via:
  - `resources/join_compounds.txt` (token normalization)
  - `resources/overrides_lexicon.txt` (stable pronunciation)

---

## Roadmap

- Add audio corpus folder + AAC→WAV conversion helpers
- Forced alignment integration (e.g., MFA)
- Pronunciation scoring / error detection on aligned segments

---

## License

If you plan to open-source fully, add a `LICENSE` file (e.g., MIT).
