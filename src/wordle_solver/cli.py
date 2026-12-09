"""Interactive CLI for the Wordle Solver."""

from __future__ import annotations

from wordle_solver.solver import GuessConstraint, solve


def main() -> None:
    """Run an interactive Wordle Solver session in the terminal."""
    print("Wordle Solver CLI")
    print("Enter each guess and feedback using G (green), Y (yellow), B (grey).")
    print("Example: sabal GGBBB   |   Type 'reset' to clear, 'quit' to exit.\n")

    guesses: list[GuessConstraint] = []
    while True:
        raw = input(f"Guess #{len(guesses) + 1} (word feedback): ").strip()
        if not raw:
            continue
        cmd = raw.lower()
        if cmd in {"quit", "exit", "q"}:
            break
        if cmd == "reset":
            guesses.clear()
            print("Board reset.\n")
            continue

        parts = raw.split()
        if len(parts) != 2:
            print("Please enter '<5-letter-word> <5-char-GYB>', e.g. 'sabal GGBBB'.")
            continue

        try:
            guesses.append(GuessConstraint(word=parts[0], feedback=parts[1]))
        except ValueError as exc:
            print(f"Invalid input: {exc}")
            continue

        result = solve(guesses, top_n=10)
        print(f"\nMatches remaining: {result['total_matches']}")
        if result["suggestions"]:
            top_words = ", ".join(s["word"].upper() for s in result["suggestions"])
            print(f"Top suggestions: {top_words}\n")
        else:
            print("No matching words found. Check your colors or type 'reset'.\n")


if __name__ == "__main__":
    main()
