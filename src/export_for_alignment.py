import os
from pathlib import Path
from typing import Dict, Any, List

from src.extract_phonemes import (
    text_to_phonemes,
    tokens_to_transcript,
    unique_words_in_order,
)

def write_transcript_lab(tokens: List[str], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    transcript_line = tokens_to_transcript(tokens)
    out_path.write_text(transcript_line + "\n", encoding="utf-8")

def write_lexicon_txt(result: Dict[str, Any], out_path: Path) -> None:
    """
    Writes a simple lexicon:
      word<TAB>PH1 PH2 PH3
    Uses phones WITHOUT stress digits (result["words"][i]["phones"])
    Only includes unique words in the order they appear in tokens.
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)

    tokens = result["tokens"]
    uniq = unique_words_in_order(tokens)

    # map word -> phones (first occurrence in result["words"])
    word_to_phones = {}
    for item in result["words"]:
        w = item["word"]
        if w in word_to_phones:
            continue
        if item["status"] != "OK" or not item["phones"]:
            word_to_phones[w] = None
        else:
            word_to_phones[w] = item["phones"]

    lines = []
    oov_words = []

    for w in uniq:
        phones = word_to_phones.get(w)
        if not phones:
            oov_words.append(w)
            continue
        lines.append(f"{w}\t" + " ".join(phones))

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    if oov_words:
        # helpful side-file for debugging/integration
        oov_path = out_path.parent / "oov_words.txt"
        oov_path.write_text("\n".join(sorted(set(oov_words))) + "\n", encoding="utf-8")

def export_alignment_files(text: str, out_dir: str = "out") -> Dict[str, Any]:
    result = text_to_phonemes(text)
    out_dir = Path(out_dir)

    write_transcript_lab(result["tokens"], out_dir / "transcript.lab")
    write_lexicon_txt(result, out_dir / "lexicon.txt")

    # Optional: save the JSON too (useful for debugging)
    (out_dir / "phonemes.json").write_text(
        __import__("json").dumps(result, indent=2),
        encoding="utf-8"
    )

    return result

if __name__ == "__main__":
    sample = "I prefer coffee. I'm fine, don't worry!"
    export_alignment_files(sample, out_dir="out")
    print("Wrote: out/transcript.lab, out/lexicon.txt, out/phonemes.json")