(() => {
  const ROWS = 6;
  const COLS = 5;
  const COLOR_CYCLE = ["B", "Y", "G"];
  const KEYBOARD_ROWS = [
    ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
    ["A", "S", "D", "F", "G", "H", "J", "K", "L"],
    ["ENTER", "Z", "X", "C", "V", "B", "N", "M", "BACK"]
  ];

  let grid = createEmptyGrid();
  let activeRow = 0;
  let wordList = null;
  let wordListPromise = null;
  let deferredInstallPrompt = null;

  const boardEl = document.getElementById("board");
  const keyboardEl = document.getElementById("keyboard");
  const suggestionsEl = document.getElementById("suggestions-list");
  const allMatchesEl = document.getElementById("all-matches-list");
  const matchCountEl = document.getElementById("match-count");
  const previewCountEl = document.getElementById("preview-count");
  const statusBadgeEl = document.getElementById("status-badge");
  const mobileMatchPillEl = document.getElementById("mobile-match-pill");
  const mobileStripEl = document.getElementById("mobile-suggestions-strip");
  const toastEl = document.getElementById("toast");

  const undoBtn = document.getElementById("undo-btn");
  const resetBtn = document.getElementById("reset-btn");
  const themeBtn = document.getElementById("theme-btn");
  const helpBtn = document.getElementById("help-btn");
  const closeHelpBtn = document.getElementById("close-help-btn");
  const helpModal = document.getElementById("help-modal");
  const installBtn = document.getElementById("install-btn");

  function createEmptyGrid() {
    return Array.from({ length: ROWS }, () => ({
      committed: false,
      cells: Array.from({ length: COLS }, () => ({ letter: "", state: "B" }))
    }));
  }

  let toastTimer = null;
  function showToast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.add("hidden"), 2000);
  }

  function getRowWord(rowIdx) {
    return grid[rowIdx].cells.map((c) => c.letter).join("");
  }

  function getRowFeedback(rowIdx) {
    return grid[rowIdx].cells.map((c) => c.state).join("");
  }

  function getKnownGreenLetter(col) {
    for (let r = 0; r < ROWS; r++) {
      if (!grid[r].committed) continue;
      const cell = grid[r].cells[col];
      if (cell.state === "G" && cell.letter) {
        return cell.letter;
      }
    }
    return null;
  }

  function defaultStateFor(letter, col) {
    const knownGreen = getKnownGreenLetter(col);
    return knownGreen && knownGreen === letter ? "G" : "B";
  }

  function getCommittedGuesses() {
    const guesses = [];
    for (let r = 0; r < ROWS; r++) {
      if (grid[r].committed) {
        const word = getRowWord(r);
        if (word.length === COLS) {
          guesses.push({ word, feedback: getRowFeedback(r) });
        }
      }
    }
    return guesses;
  }

  function renderBoard() {
    boardEl.innerHTML = "";
    const currentLen = activeRow < ROWS ? getRowWord(activeRow).length : 0;

    for (let r = 0; r < ROWS; r++) {
      const rowEl = document.createElement("div");
      rowEl.className = "row";

      for (let c = 0; c < COLS; c++) {
        const cell = grid[r].cells[c];
        const tile = document.createElement("button");
        tile.type = "button";
        tile.className = "tile";
        tile.textContent = cell.letter;

        if (cell.letter) {
          tile.classList.add("filled");
          tile.dataset.state = cell.state;
        }
        if (r === activeRow && c === Math.min(currentLen, COLS - 1) && !grid[r].committed) {
          tile.classList.add("active-cell");
        }

        tile.addEventListener("click", () => handleTileClick(r, c));
        rowEl.appendChild(tile);
      }
      boardEl.appendChild(rowEl);
    }
  }

  function renderKeyboard() {
    const keyStates = {};
    const priority = { B: 1, Y: 2, G: 3 };

    for (let r = 0; r < ROWS; r++) {
      if (!grid[r].committed) continue;
      for (let c = 0; c < COLS; c++) {
        const { letter, state } = grid[r].cells[c];
        if (!letter) continue;
        const prev = keyStates[letter];
        if (!prev || priority[state] > priority[prev]) {
          keyStates[letter] = state;
        }
      }
    }

    keyboardEl.innerHTML = "";
    KEYBOARD_ROWS.forEach((row, rowIdx) => {
      const rowEl = document.createElement("div");
      rowEl.className = rowIdx === 1 ? "kb-row middle" : "kb-row";
      for (const key of row) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "kb-key";
        if (key === "ENTER" || key === "BACK") {
          btn.classList.add("wide");
          btn.textContent = key === "BACK" ? "⌫" : "ENTER";
        } else {
          btn.textContent = key;
          if (keyStates[key]) {
            btn.dataset.state = keyStates[key];
          }
        }
        btn.addEventListener("click", () => handleKeyInput(key));
        rowEl.appendChild(btn);
      }
      keyboardEl.appendChild(rowEl);
    });
  }

  function handleTileClick(r, c) {
    const cell = grid[r].cells[c];
    if (!cell.letter) return;
    const nextIdx = (COLOR_CYCLE.indexOf(cell.state) + 1) % COLOR_CYCLE.length;
    cell.state = COLOR_CYCLE[nextIdx];
    renderBoard();
    if (grid[r].committed) {
      renderKeyboard();
      fetchSuggestions();
    }
  }

  function handleKeyInput(key) {
    if (key === "ENTER") {
      commitActiveRow();
      return;
    }

    if (key === "BACK") {
      if (activeRow < ROWS && getRowWord(activeRow).length > 0) {
        const cells = grid[activeRow].cells;
        for (let c = COLS - 1; c >= 0; c--) {
          if (cells[c].letter) {
            cells[c].letter = "";
            cells[c].state = "B";
            break;
          }
        }
        renderBoard();
        return;
      }
      if (activeRow > 0) {
        activeRow -= 1;
        grid[activeRow].committed = false;
        grid[activeRow].cells[COLS - 1] = { letter: "", state: "B" };
        renderBoard();
        renderKeyboard();
        fetchSuggestions();
      }
      return;
    }

    if (/^[A-Z]$/.test(key)) {
      if (activeRow >= ROWS) {
        showToast("Board full — Undo or Reset");
        return;
      }
      const cells = grid[activeRow].cells;
      let filledLen = 0;
      for (let c = 0; c < COLS; c++) {
        if (!cells[c].letter) {
          cells[c].letter = key;
          cells[c].state = defaultStateFor(key, c);
          filledLen = c + 1;
          break;
        }
        filledLen = c + 1;
      }
      if (filledLen === COLS) {
        commitActiveRow();
      } else {
        renderBoard();
      }
    }
  }

  function commitActiveRow() {
    if (activeRow >= ROWS) {
      fetchSuggestions();
      return;
    }
    const word = getRowWord(activeRow);
    if (word.length === 0) {
      fetchSuggestions();
      return;
    }
    if (word.length < COLS) {
      showToast("Not enough letters");
      return;
    }

    grid[activeRow].committed = true;
    activeRow += 1;
    renderBoard();
    renderKeyboard();
    fetchSuggestions();
  }

  function fillSuggestionWord(word) {
    const upper = word.toUpperCase();
    if (activeRow >= ROWS) {
      showToast("All 6 rows used — Undo or Reset");
      return;
    }
    for (let c = 0; c < COLS; c++) {
      const ch = upper[c];
      grid[activeRow].cells[c] = {
        letter: ch,
        state: defaultStateFor(ch, c)
      };
    }
    commitActiveRow();
    showToast(`Added ${upper} — tap tiles to set colors`);
  }

  function loadWordList() {
    if (wordList) return Promise.resolve(wordList);
    if (!wordListPromise) {
      wordListPromise = fetch("./words.json")
        .then((res) => {
          if (!res.ok) throw new Error(`Dictionary error (${res.status})`);
          return res.json();
        })
        .then((words) => {
          wordList = words;
          return words;
        });
    }
    return wordListPromise;
  }

  async function fetchSuggestions() {
    const guesses = getCommittedGuesses();
    statusBadgeEl.textContent = "Solving…";
    statusBadgeEl.classList.remove("empty");

    try {
      const words = await loadWordList();
      const data = window.WordleSolver.solve(guesses, words, 12);
      renderSuggestions(data, guesses.length);
    } catch (err) {
      statusBadgeEl.textContent = "Error";
      statusBadgeEl.classList.add("empty");
      mobileMatchPillEl.textContent = "Offline";
      mobileMatchPillEl.classList.add("empty");
      showToast("Could not load dictionary");
    }
  }

  function renderSuggestions(data, guessCount) {
    const { total_matches, suggestions, matches_preview } = data;

    matchCountEl.textContent =
      guessCount === 0
        ? `Best openers (${total_matches.toLocaleString()} words)`
        : `${total_matches.toLocaleString()} possible word${total_matches === 1 ? "" : "s"}`;

    if (total_matches === 0) {
      statusBadgeEl.textContent = "0 matches";
      statusBadgeEl.classList.add("empty");
      mobileMatchPillEl.textContent = "0 left";
      mobileMatchPillEl.classList.add("empty");
    } else if (total_matches === 1) {
      statusBadgeEl.textContent = "Solved!";
      statusBadgeEl.classList.remove("empty");
      mobileMatchPillEl.textContent = "1 match";
      mobileMatchPillEl.classList.remove("empty");
    } else {
      statusBadgeEl.textContent = `${guessCount} guess${guessCount === 1 ? "" : "es"}`;
      statusBadgeEl.classList.remove("empty");
      mobileMatchPillEl.textContent =
        guessCount === 0 ? "Openers" : `${total_matches} left`;
      mobileMatchPillEl.classList.remove("empty");
    }

    // Desktop + below-the-fold suggestions & mobile horizontal suggestion strip
    suggestionsEl.innerHTML = "";
    mobileStripEl.innerHTML = "";

    if (!suggestions.length) {
      suggestionsEl.innerHTML =
        '<p class="hint-text" style="grid-column: 1 / -1;">No matching words. Check your tile colors or undo a row.</p>';
      mobileStripEl.innerHTML =
        '<span class="hint-text">No matches — check colors or tap ↩</span>';
    } else {
      for (const item of suggestions) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "suggestion-card";
        const metricLabel =
          item.metric === "bits"
            ? `${item.score} bits`
            : item.metric === "exact"
              ? "Answer"
              : `${item.score}`;
        btn.innerHTML = `
          <span class="suggestion-word">${item.word}</span>
          <span class="suggestion-score">${metricLabel}</span>
        `;
        btn.addEventListener("click", () => fillSuggestionWord(item.word));
        suggestionsEl.appendChild(btn);

        const mChip = document.createElement("button");
        mChip.type = "button";
        mChip.className = "mobile-chip";
        mChip.textContent = item.word;
        mChip.addEventListener("click", () => fillSuggestionWord(item.word));
        mobileStripEl.appendChild(mChip);
      }
    }

    previewCountEl.textContent = matches_preview.length;
    allMatchesEl.innerHTML = "";
    for (const word of matches_preview) {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "match-chip";
      chip.textContent = word;
      chip.addEventListener("click", () => fillSuggestionWord(word));
      allMatchesEl.appendChild(chip);
    }
  }

  function undoRow() {
    if (activeRow < ROWS && getRowWord(activeRow).length > 0) {
      grid[activeRow].cells = Array.from({ length: COLS }, () => ({
        letter: "",
        state: "B"
      }));
      renderBoard();
      return;
    }
    if (activeRow > 0) {
      activeRow -= 1;
      grid[activeRow].committed = false;
      renderBoard();
      renderKeyboard();
      fetchSuggestions();
    }
  }

  function resetGame() {
    grid = createEmptyGrid();
    activeRow = 0;
    renderBoard();
    renderKeyboard();
    fetchSuggestions();
  }

  document.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (!helpModal.classList.contains("hidden")) {
      if (e.key === "Escape") helpModal.classList.add("hidden");
      return;
    }
    if (e.key === "Enter") {
      e.preventDefault();
      handleKeyInput("ENTER");
    } else if (e.key === "Backspace") {
      e.preventDefault();
      handleKeyInput("BACK");
    } else if (/^[a-zA-Z]$/.test(e.key)) {
      handleKeyInput(e.key.toUpperCase());
    }
  });

  undoBtn.addEventListener("click", undoRow);
  resetBtn.addEventListener("click", resetGame);

  themeBtn.addEventListener("click", () => {
    const html = document.documentElement;
    const next = html.dataset.theme === "dark" ? "light" : "dark";
    html.dataset.theme = next;
    localStorage.setItem("wordle-solver-theme", next);
  });

  helpBtn.addEventListener("click", () => helpModal.classList.remove("hidden"));
  closeHelpBtn.addEventListener("click", () => helpModal.classList.add("hidden"));
  helpModal.addEventListener("click", (e) => {
    if (e.target === helpModal) helpModal.classList.add("hidden");
  });

  const savedTheme = localStorage.getItem("wordle-solver-theme");
  if (savedTheme === "light" || savedTheme === "dark") {
    document.documentElement.dataset.theme = savedTheme;
  }

  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferredInstallPrompt = e;
    installBtn.classList.remove("hidden");
  });

  installBtn.addEventListener("click", async () => {
    if (!deferredInstallPrompt) return;
    deferredInstallPrompt.prompt();
    await deferredInstallPrompt.userChoice;
    deferredInstallPrompt = null;
    installBtn.classList.add("hidden");
  });

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
  }

  renderBoard();
  renderKeyboard();
  fetchSuggestions();
})();
