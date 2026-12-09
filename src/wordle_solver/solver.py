"""Exact Wordle constraint solver and information-theoretic word ranker."""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass
from typing import Iterable, Sequence

from wordle_solver.words import get_word_list

VALID_FEEDBACK_CHARS = frozenset({"G", "Y", "B"})


@dataclass(frozen=True)
class GuessConstraint:
    """A single 5-letter Wordle guess and its 5-char feedback ('G', 'Y', 'B')."""

    word: str
    feedback: str

    def __post_init__(self) -> None:
        normalized_word = self.word.strip().lower()
        normalized_fb = self.feedback.strip().upper()
        if len(normalized_word) != 5 or not normalized_word.isalpha():
            raise ValueError(f"Guess word must be 5 letters, got: {self.word!r}")
        if len(normalized_fb) != 5 or any(
            ch not in VALID_FEEDBACK_CHARS for ch in normalized_fb
        ):
            raise ValueError(
                f"Feedback must be 5 chars of G/Y/B, got: {self.feedback!r}"
            )
        object.__setattr__(self, "word", normalized_word)
        object.__setattr__(self, "feedback", normalized_fb)


def compute_feedback(guess: str, secret: str) -> str:
    """Compute official Wordle 5-char feedback ('G', 'Y', 'B') for guess vs secret."""
    result = ["B"] * 5
    remaining = Counter()

    for i in range(5):
        if guess[i] == secret[i]:
            result[i] = "G"
        else:
            remaining[secret[i]] += 1

    for i in range(5):
        if result[i] == "B" and remaining[guess[i]] > 0:
            result[i] = "Y"
            remaining[guess[i]] -= 1

    return "".join(result)


def matches_guess(candidate: str, word: str, feedback: str) -> bool:
    """Return True iff candidate satisfies the exact Wordle constraints of (word, feedback)."""
    for i in range(5):
        fb = feedback[i]
        if fb == "G":
            if candidate[i] != word[i]:
                return False
        else:
            # Both 'Y' and 'B' guarantee candidate[i] != word[i]
            if candidate[i] == word[i]:
                return False

    for ch in set(word):
        gy_count = sum(
            1 for i in range(5) if word[i] == ch and feedback[i] in ("G", "Y")
        )
        has_grey = any(word[i] == ch and feedback[i] == "B" for i in range(5))
        cand_count = candidate.count(ch)
        if has_grey:
            if cand_count != gy_count:
                return False
        elif cand_count < gy_count:
            return False

    return True


def filter_words(
    guesses: Sequence[GuessConstraint],
    word_list: Iterable[str] | None = None,
) -> list[str]:
    """Filter words that satisfy every guess constraint."""
    words = word_list if word_list is not None else get_word_list()
    if not guesses:
        return list(words)

    return [
        w
        for w in words
        if all(matches_guess(w, g.word, g.feedback) for g in guesses)
    ]


def rank_candidates(candidates: Sequence[str], top_n: int = 15) -> list[dict[str, float | str]]:
    """Rank valid candidates by expected information gain (entropy) or letter frequency."""
    n = len(candidates)
    if n == 0:
        return []
    if n == 1:
        return [{"word": candidates[0], "score": 0.0, "metric": "exact"}]

    if n <= 200:
        scored: list[tuple[float, str]] = []
        for guess in candidates:
            buckets: Counter[str] = Counter()
            for secret in candidates:
                buckets[compute_feedback(guess, secret)] += 1
            entropy = -sum(
                (cnt / n) * math.log2(cnt / n) for cnt in buckets.values()
            )
            # Slight tie-breaker for 5 distinct letters
            tie_breaker = len(set(guess)) * 1e-4
            scored.append((entropy + tie_breaker, guess))
        scored.sort(key=lambda item: (-item[0], item[1]))
        return [
            {"word": word, "score": round(score, 2), "metric": "bits"}
            for score, word in scored[:top_n]
        ]

    # Fast positional + unique letter frequency heuristic for large candidate sets
    letter_freq: Counter[str] = Counter()
    pos_freq: list[Counter[str]] = [Counter() for _ in range(5)]
    for w in candidates:
        for ch in set(w):
            letter_freq[ch] += 1
        for i, ch in enumerate(w):
            pos_freq[i][ch] += 1

    scored_freq: list[tuple[float, str]] = []
    for w in candidates:
        unique_score = sum(letter_freq[ch] for ch in set(w)) / n
        pos_score = sum(pos_freq[i][w[i]] for i in range(5)) / n
        total = unique_score + 0.5 * pos_score
        scored_freq.append((total, w))

    scored_freq.sort(key=lambda item: (-item[0], item[1]))
    return [
        {"word": word, "score": round(score, 2), "metric": "freq"}
        for score, word in scored_freq[:top_n]
    ]


def solve(
    guesses: Sequence[GuessConstraint],
    top_n: int = 15,
    word_list: Iterable[str] | None = None,
) -> dict:
    """Filter matching words and return ranked suggestions plus total match count."""
    candidates = filter_words(guesses, word_list=word_list)
    suggestions = rank_candidates(candidates, top_n=top_n)
    return {
        "total_matches": len(candidates),
        "suggestions": suggestions,
        "matches_preview": candidates[:100],
    }
