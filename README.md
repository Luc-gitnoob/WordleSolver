# Wordle Solver

An interactive Wordle Solver with exact duplicate-letter constraint logic, information-gain (Shannon entropy) word ranking, and a responsive Wordle-style Progressive Web App (PWA) for both desktop and mobile.

## Features

- **Exact Wordle Logic**: Correctly handles duplicate letters (e.g., if `SABAL` gets Green `S`, Green `A`, and Grey `B`, `A`, `L`, words with two `A`s are strictly excluded).
- **Smart Suggestions**: Ranks candidates by Shannon entropy (bits of information) when `<= 200` matches remain, and by positional + unique letter frequency for larger pools.
- **Intuitive Wordle UI**:
  - 6x5 Wordle board with physical & on-screen keyboard support.
  - Tap/click any tile to cycle **Grey → Yellow → Green**.
  - Keeps all your previous guesses visible as you play—no manual `!`/`?` syntax and no resetting after suggestions.
  - One-tap fill from suggestions into the next row.
- **Installable PWA**: Installable as a standalone app on Desktop (Chrome/Edge) and Mobile (Android/iOS Safari).

## Project Structure

```
Wordle/
├── src/wordle_solver/
│   ├── __init__.py
│   ├── app.py          # FastAPI server + API endpoints
│   ├── cli.py          # Interactive terminal CLI
│   ├── solver.py       # Exact constraint matching + entropy/frequency ranking
│   └── words.py        # 5-letter dictionary loader
├── static/             # Wordle-style PWA frontend (HTML/CSS/JS/manifest/SW/icons)
├── tests/              # Unit & API tests
├── legacy/             # Original prototype scripts
├── pyproject.toml
├── requirements.txt
└── render.yaml         # Render deployment config
```

## Run Locally

```bash
pip install -r requirements.txt
$env:PYTHONPATH = "src"
uvicorn wordle_solver.app:app --reload
```

Open `http://127.0.0.1:8000` in your browser.

## Run Tests

```bash
python -m pytest
```
