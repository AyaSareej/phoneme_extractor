from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List, Tuple, Any
from collections import Counter

from src.extract_phonemes import (
    tokenize,
    lookup_with_lexicons,
    g2p_fallback,
    filter_pronunciations,
    choose_pronunciation,
    split_phones,
    tokens_to_transcript,
)

# ---------- Config ----------
SPEAKER_ID = "S01"

BASE_DIR = Path(__file__).resolve().parents[1]
SENTENCES_PATH = BASE_DIR / "data" / "sentences.txt"

CORPUS_DIR = BASE_DIR / "corpus_text"
LEXICON_DIR = BASE_DIR / "lexicon"

# These should match your actual resource filenames
LIBRI_PATH = str(BASE_DIR / "resources" / "librispeech-lexicon.txt")
OVERRIDES_PATH = str(BASE_DIR / "resources" / "overrides_lexicon.txt")


def sentence_id(i: int) -> str:
    return f"{SPEAKER_ID}_{i:04d}"


def get_pronunciations(word: str) -> List[str]:
    """Priority: overrides -> libri -> cmu -> g2p"""
    prons = lookup_with_lexicons(word, LIBRI_PATH, OVERRIDES_PATH)
    if not prons:
        prons = g2p_fallback(word)
    return prons


def choose_word_phones(word: str) -> Tuple[str | None, List[str] | None]:
    """
    Returns:
      chosen_phones_stress (string) OR None
      chosen_phones_no_stress (list) OR None
    """
    prons = get_pronunciations(word)
    valid = filter_pronunciations(prons)
    chosen = choose_pronunciation(valid)  # deterministic: first valid
    if not chosen:
        return None, None
    split = split_phones(chosen)
    return chosen, split["phones"]


def build() -> None:
    CORPUS_DIR.mkdir(parents=True, exist_ok=True)
    LEXICON_DIR.mkdir(parents=True, exist_ok=True)

    if not SENTENCES_PATH.exists():
        raise FileNotFoundError(f"Missing: {SENTENCES_PATH}")

    lines = [ln.strip() for ln in SENTENCES_PATH.read_text(encoding="utf-8").splitlines()]
    sentences = [ln for ln in lines if ln]

    if not sentences:
        raise ValueError("sentences.txt is empty (no non-empty lines).")

    # Collect unique words across all sentences (in a stable order)
    unique_words: List[str] = []
    seen = set()

    metadata_rows = []
    oov_counter = Counter()

    # 1) Write .lab files + metadata
    for idx, original in enumerate(sentences, start=1):
        sid = sentence_id(idx)

        tokens = tokenize(original)
        transcript = tokens_to_transcript(tokens)

        # Save .lab file
        lab_path = CORPUS_DIR / f"{sid}.lab"
        lab_path.write_text(transcript + "\n", encoding="utf-8")

        # Update unique word list
        for w in tokens:
            if w not in seen:
                seen.add(w)
                unique_words.append(w)

        metadata_rows.append({
            "id": sid,
            "original_text": original,
            "normalized_transcript": transcript,
            "token_count": len(tokens),
        })

    # 2) Build global lexicon
    lex_lines = []
    for w in unique_words:
        chosen_stress, phones = choose_word_phones(w)
        if not phones:
            oov_counter[w] += 1
            continue
        lex_lines.append(f"{w}\t" + " ".join(phones))

    (LEXICON_DIR / "lexicon_global.txt").write_text("\n".join(lex_lines) + "\n", encoding="utf-8")

    # 3) Write oov report
    oov_words = sorted(oov_counter.keys())
    (LEXICON_DIR / "oov_words.txt").write_text(
        "\n".join(oov_words) + ("\n" if oov_words else ""),
        encoding="utf-8"
    )

    # 4) Write metadata.csv
    with (CORPUS_DIR / "metadata.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["id", "original_text", "normalized_transcript", "token_count"],
        )
        writer.writeheader()
        writer.writerows(metadata_rows)

    # 5) Console summary
    total_tokens = sum(int(r["token_count"]) for r in metadata_rows)
    print("=== Corpus Text Build Complete ===")
    print(f"Sentences:         {len(sentences)}")
    print(f"Total tokens:      {total_tokens}")
    print(f"Unique words:      {len(unique_words)}")
    print(f"OOV unique words:  {len(oov_words)}")
    print(f"Wrote transcripts: {CORPUS_DIR.resolve()}")
    print(f"Wrote lexicon:     {(LEXICON_DIR / 'lexicon_global.txt').resolve()}")
    print(f"Wrote metadata:    {(CORPUS_DIR / 'metadata.csv').resolve()}")


if __name__ == "__main__":
    build()