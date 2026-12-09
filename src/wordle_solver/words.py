"""Word list loading for the Wordle Solver."""

from functools import lru_cache
from english_words import get_english_words_set

# Common standard Wordle words that may not appear in web2
_EXTRA_WORDS = {
    "salet",
    "roate",
    "reast",
    "soare",
    "raise",
    "crate",
    "slate",
    "crane",
    "trace",
    "stare",
}


@lru_cache(maxsize=1)
def get_word_list() -> tuple[str, ...]:
    """Return a sorted tuple of valid 5-letter lowercase ASCII words."""
    raw_words = get_english_words_set(["web2"], lower=True)
    words = {
        w.lower()
        for w in raw_words
        if len(w) == 5 and w.isalpha() and w.isascii()
    }
    words.update(_EXTRA_WORDS)
    return tuple(sorted(words))
