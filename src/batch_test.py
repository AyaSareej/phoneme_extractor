import json
from pathlib import Path
from collections import Counter

from src.extract_phonemes import text_to_phonemes

def main(
    in_path: str = "data/sentences_hard.txt",
    out_dir: str = "out",
    top_k: int = 20,
) -> None:
    in_path = Path(in_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if not in_path.exists():
        raise FileNotFoundError(f"Missing input file: {in_path.resolve()}")

    total_sentences = 0
    total_tokens = 0
    total_unique_words = set()

    oov_token_count = 0
    oov_counter = Counter()

    # Optional: store per-sentence summary for debugging
    per_sentence = []

    for line in in_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue

        total_sentences += 1
        result = text_to_phonemes(line)

        tokens = result["tokens"]
        total_tokens += len(tokens)
        total_unique_words.update(tokens)

        # Count OOVs (token-level)
        for w in result["words"]:
            if w["status"] == "OOV":
                oov_token_count += 1
                oov_counter[w["word"]] += 1

        per_sentence.append({
            "input_text": line,
            "token_count": len(tokens),
            "oov_count": result["oov_count"],
            "oov_words": result["oov_words"],
        })

    oov_rate = (oov_token_count / total_tokens) if total_tokens else 0.0
    top_oov = oov_counter.most_common(top_k)

    # Write oov_words.txt (unique OOV sorted)
    oov_words_unique_sorted = sorted(oov_counter.keys())
    (out_dir / "oov_words.txt").write_text(
        "\n".join(oov_words_unique_sorted) + ("\n" if oov_words_unique_sorted else ""),
        encoding="utf-8"
    )

    report = {
        "sentences": total_sentences,
        "total_tokens": total_tokens,
        "unique_words": len(total_unique_words),
        "oov_tokens": oov_token_count,
        "oov_rate": oov_rate,
        "top_oov": [{"word": w, "count": c} for w, c in top_oov],
        "per_sentence": per_sentence,  # you can remove later if too big
    }

    (out_dir / "coverage_report.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    # Console summary
    print("=== Coverage Summary ===")
    print(f"Sentences:       {total_sentences}")
    print(f"Total tokens:    {total_tokens}")
    print(f"Unique words:    {len(total_unique_words)}")
    print(f"OOV tokens:      {oov_token_count}")
    print(f"OOV rate:        {oov_rate:.2%}")
    print(f"Top {top_k} OOV words:")
    for w, c in top_oov:
        print(f"  {w:<20} {c}")

if __name__ == "__main__":
    main()