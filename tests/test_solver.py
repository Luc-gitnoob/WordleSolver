"""Tests for Wordle Solver logic and FastAPI endpoints."""

from fastapi.testclient import TestClient

from wordle_solver.app import app
from wordle_solver.solver import (
    GuessConstraint,
    compute_feedback,
    filter_words,
    matches_guess,
    solve,
)
from wordle_solver.words import get_word_list


def test_sabal_duplicate_a_grey_excludes_two_as():
    """Regression test: 'sabal' with S,A green and B,A,L grey must exclude any word with 2 'a's."""
    vocab = ["saute", "saucy", "saint", "sandy", "salsa", "sauna", "sabra", "satan", "sabal"]
    matches = filter_words([GuessConstraint("sabal", "GGBBB")], word_list=vocab)
    assert set(matches) == {"saute", "saucy", "saint", "sandy"}
    for w in matches:
        assert w.count("a") == 1
        assert "b" not in w
        assert "l" not in w


def test_sabal_on_full_dictionary():
    """Verify no word with >= 2 'a's is ever returned for 'sabal' GGBBB on full dictionary."""
    result = solve([GuessConstraint("sabal", "GGBBB")], top_n=50)
    assert result["total_matches"] > 0
    for item in result["suggestions"]:
        assert item["word"].count("a") == 1
    for word in result["matches_preview"]:
        assert word.count("a") == 1


def test_matches_guess_exact_equivalence_with_compute_feedback():
    """Prove matches_guess(w, guess, fb) iff compute_feedback(guess, w) == fb."""
    vocab = list(get_word_list()[:500]) + ["sabal", "salsa", "geese", "teeth", "crane", "slate", "eerie"]
    test_cases = [
        ("sabal", "saute"),
        ("sabal", "salsa"),
        ("geese", "creed"),
        ("geese", "crane"),
        ("teeth", "there"),
        ("eerie", "lever"),
    ]
    for guess, secret in test_cases:
        fb = compute_feedback(guess, secret)
        for candidate in vocab:
            expected = compute_feedback(guess, candidate) == fb
            assert matches_guess(candidate, guess, fb) is expected, (
                f"Mismatch for candidate={candidate}, guess={guess}, fb={fb}"
            )


def test_multi_guess_narrowing():
    """Simulate a full multi-row game without resetting state."""
    guesses = [
        GuessConstraint("stare", "GBYBB"),  # 's' green, 'a' yellow (not pos 2), 't','r','e' grey
        GuessConstraint("sabal", "GGBBB"),  # 's', 'a' green; 'b', 2nd 'a', 'l' grey
        GuessConstraint("saucy", "GGGGG"),  # exact match
    ]
    result = solve(guesses)
    assert result["matches_preview"] == ["saucy"]


def test_api_endpoints():
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    home = client.get("/")
    assert home.status_code == 200
    assert "WORDLE SOLVER" in home.text

    manifest = client.get("/manifest.json")
    assert manifest.status_code == 200

    robots = client.get("/robots.txt")
    assert robots.status_code == 200
    assert "Sitemap:" in robots.text

    sitemap = client.get("/sitemap.xml")
    assert sitemap.status_code == 200
    assert "<urlset" in sitemap.text

    res = client.post(
        "/api/solve",
        json={"guesses": [{"word": "sabal", "feedback": "GGBBB"}], "top_n": 10},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["total_matches"] > 0
    assert len(data["suggestions"]) == 10
    assert all(s["word"].count("a") == 1 for s in data["suggestions"])
