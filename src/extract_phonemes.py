import re
import json
from typing import Dict, List, Any
import pronouncing
from pathlib import Path
from functools import lru_cache
from g2p_en import G2p

PHONE_SPLIT_RE = re.compile(r"^([A-Z]+)([0-2])?$")
WORD_RE = re.compile(r"[a-zA-Z']+")
PHONE_TOKEN_RE = re.compile(r"^[A-Z]+[0-2]?$")

BASE_DIR = Path(__file__).resolve().parents[1]  # project root

JOIN_MAP_PATH = BASE_DIR / "resources" / "join_compounds.txt"
CONTRACTIONS_PATH = BASE_DIR / "resources" / "contractions_map.txt"

LIBRI_PATH = str(BASE_DIR / "resources" / "librispeech-lexicon.txt")
OVERRIDES_PATH = str(BASE_DIR / "resources" / "overrides_lexicon.txt")

def load_contractions_map(path: Path) -> dict[str, list[str]]:
    """
    Loads contractions map:
      contraction<TAB>expanded tokens (space-separated)
    Returns: {"i'm": ["i","am"], ...}
    """
    cmap: dict[str, list[str]] = {}
    if not path.exists():
        return cmap

    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "\t" not in line:
            continue
        src, dst = line.split("\t", 1)
        src = src.strip().lower()
        dst_tokens = [t for t in dst.strip().lower().split() if t]
        if src and dst_tokens:
            cmap[src] = dst_tokens

    return cmap

def load_join_map(path: Path) -> dict[str, str]:
    join_map = {}
    if not path.exists():
        return join_map
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        src, dst = line.split()
        join_map[src.lower()] = dst.lower()
    return join_map

JOIN_MAP = load_join_map(JOIN_MAP_PATH)
CONTRACTIONS = load_contractions_map(CONTRACTIONS_PATH)

def is_valid_pronunciation(pron: str) -> bool:
    """
    A pronunciation is valid if every token looks like ARPAbet with optional stress digit.
    Reject anything containing '#', or tokens not matching PHONE_TOKEN_RE.
    """
    if not pron or "#" in pron:
        return False
    tokens = pron.split()
    return all(PHONE_TOKEN_RE.match(t) for t in tokens)

# Optional: cache lexicon loading so it loads once
@lru_cache(maxsize=4)
def load_lexicon(path: str) -> dict[str, list[str]]:
    """
    Loads a lexicon file into:
      { word: ["PH1 PH2 ...", "ALT ..."] }

    Supports both:
      word<TAB>PHONES...
      word PHONES...
    """
    lex = {}
    p = Path(path)
    if not p.exists():
        return lex

    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        # First try tab-separated
        if "\t" in line:
            w, pron = line.split("\t", 1)
        else:
            parts = line.split()
            if len(parts) < 2:
                continue
            w, pron = parts[0], " ".join(parts[1:])

        w = w.lower()
        pron = pron.strip()

        # Keep only valid pronunciations (your filter)
        if is_valid_pronunciation(pron):
            lex.setdefault(w, []).append(pron)

    return lex

def lookup_with_lexicons(word: str, libri_path: str, overrides_path: str) -> list[str]:
    """
    Returns list of pronunciations (phones with optional stress digits).
    Priority: overrides -> LibriSpeech lexicon -> CMUdict
    """
    word = word.lower()

    overrides = load_lexicon(overrides_path)
    if word in overrides:
        return overrides[word]

    libri = load_lexicon(libri_path)
    if word in libri:
        return libri[word]

    # fallback: CMUdict via pronouncing
    return pronouncing.phones_for_word(word)

_g2p = None

def g2p_fallback(word: str) -> list[str]:
    """
    Returns a list of pronunciation strings (space-separated phones).
    g2p-en outputs tokens including spaces; we keep only valid phone tokens.
    """
    global _g2p
    if _g2p is None:
        _g2p = G2p()

    # g2p-en expects a string; output is list of tokens
    out = _g2p(word)

    phones = []
    for t in out:
        # g2p-en may output ' ' separators
        if not t or t.isspace():
            continue
        # keep only ARPAbet-ish tokens
        if PHONE_TOKEN_RE.match(t):
            phones.append(t)

    if not phones:
        return []
    return [" ".join(phones)]

#################################################


def filter_pronunciations(prons: List[str]) -> List[str]:
    return [p for p in prons if is_valid_pronunciation(p)]

def tokenize(text: str) -> List[str]:
    text = text.strip().replace("’", "'").lower()

    # normalize dash variants to hyphen
    text = re.sub(r"[–—−]", "-", text)

    # apply join exceptions (data-driven, e.g., wi-fi -> wifi)
    for src, dst in JOIN_MAP.items():
        text = re.sub(rf"\b{re.escape(src)}\b", dst, text)

    # default: split hyphens into spaces (re-enter -> re enter)
    text = text.replace("-", " ")

    raw = WORD_RE.findall(text)

    tokens: List[str] = []
    for w in raw:
        if w in CONTRACTIONS:
            tokens.extend(CONTRACTIONS[w])
        else:
            tokens.append(w)
    return tokens

def choose_pronunciation(valid_prons: List[str]) -> str | None:
    return valid_prons[0] if valid_prons else None

def split_phones(phones_with_stress: str) -> Dict[str, Any]:
    """
    Input: "P R IH0 F ER1"
    Output:
      phones: ["P","R","IH","F","ER"]
      stress: ["", "", "0", "", "1"]  (or None for no stress)
    """
    phones = []
    stress = []
    for p in phones_with_stress.split():
        m = PHONE_SPLIT_RE.match(p)
        if not m:
            phones.append(p)
            stress.append(None)
            continue
        base = m.group(1)
        s = m.group(2)
        phones.append(base)
        stress.append(s)  # None if no digit
    return {"phones": phones, "stress": stress}

@lru_cache(maxsize=50000)
def get_pronunciations_cached(word: str) -> tuple[str, ...]:
    """
    Cached pronunciation retrieval.
    Priority: overrides -> LibriSpeech -> CMUdict -> G2P
    Returns a tuple so it can be cached safely.
    """
    word = word.lower()

    # 1) overrides + LibriSpeech
    prons = lookup_with_lexicons(word, LIBRI_PATH, OVERRIDES_PATH)

    # 2) CMUdict
    if not prons:
        prons = pronouncing.phones_for_word(word)

    # 3) G2P fallback
    if not prons:
        prons = g2p_fallback(word)

    return tuple(prons)


def text_to_phonemes(text: str) -> Dict[str, Any]:
    tokens = tokenize(text)

    items = []
    oov = []

    for w in tokens:
        prons = list(get_pronunciations_cached(w))
        data = {"word": w, "pronunciations": prons}

        valid_variants = filter_pronunciations(data["pronunciations"])
        chosen = choose_pronunciation(valid_variants)
        if chosen is None:
            oov.append(w)
            items.append({
                "word": w,
                "status": "OOV",
                "phones_stress": None,
                "phones": None,
                "stress": None,
                "variants": valid_variants
            })
        else:
            split = split_phones(chosen)
            items.append({
                "word": w,
                "status": "OK",
                "phones_stress": chosen,
                "phones": split["phones"],
                "stress": split["stress"],
                "variants": valid_variants
            })

    return {
        "input_text": text,
        "tokens": tokens,
        "oov_count": len(oov),
        "oov_words": sorted(set(oov)),
        "words": items
    }

def tokens_to_transcript(tokens: List[str]) -> str:
    # EXACTLY match alignment text
    return " ".join(tokens)

def unique_words_in_order(tokens: List[str]) -> List[str]:
    seen = set()
    uniq = []
    for w in tokens:
        if w not in seen:
            seen.add(w)
            uniq.append(w)
    return uniq

if __name__ == "__main__":
    sample = "I prefer coffee. I'm fine, don't worry!"
    result = text_to_phonemes(sample)
    print(json.dumps(result, indent=2))