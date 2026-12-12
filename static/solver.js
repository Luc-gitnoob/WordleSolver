(function (global) {
  "use strict";

  function computeFeedback(guess, secret) {
    const result = ["B", "B", "B", "B", "B"];
    const remaining = Object.create(null);

    for (let i = 0; i < 5; i++) {
      if (guess[i] === secret[i]) {
        result[i] = "G";
      } else {
        const ch = secret[i];
        remaining[ch] = (remaining[ch] || 0) + 1;
      }
    }

    for (let i = 0; i < 5; i++) {
      if (result[i] === "B") {
        const ch = guess[i];
        if (remaining[ch] > 0) {
          result[i] = "Y";
          remaining[ch] -= 1;
        }
      }
    }

    return result.join("");
  }

  function matchesGuess(candidate, word, feedback) {
    for (let i = 0; i < 5; i++) {
      const fb = feedback[i];
      if (fb === "G") {
        if (candidate[i] !== word[i]) return false;
      } else {
        // Both 'Y' and 'B' guarantee candidate[i] !== word[i]
        if (candidate[i] === word[i]) return false;
      }
    }

    const seen = new Set();
    for (let i = 0; i < 5; i++) {
      const ch = word[i];
      if (seen.has(ch)) continue;
      seen.add(ch);

      let gyCount = 0;
      let hasGrey = false;
      for (let j = 0; j < 5; j++) {
        if (word[j] === ch) {
          if (feedback[j] === "B") hasGrey = true;
          else gyCount += 1;
        }
      }

      let candCount = 0;
      for (let j = 0; j < 5; j++) {
        if (candidate[j] === ch) candCount += 1;
      }

      if (hasGrey) {
        if (candCount !== gyCount) return false;
      } else if (candCount < gyCount) {
        return false;
      }
    }

    return true;
  }

  function filterWords(guesses, wordList) {
    if (!guesses || guesses.length === 0) {
      return wordList.slice();
    }

    const normalized = guesses.map((g) => ({
      word: g.word.trim().toLowerCase(),
      feedback: g.feedback.trim().toUpperCase()
    }));

    return wordList.filter((w) => {
      for (let i = 0; i < normalized.length; i++) {
        if (!matchesGuess(w, normalized[i].word, normalized[i].feedback)) {
          return false;
        }
      }
      return true;
    });
  }

  function countUniqueLetters(word) {
    return new Set(word).size;
  }

  function rankCandidates(candidates, topN) {
    const limit = topN || 12;
    const n = candidates.length;
    if (n === 0) return [];
    if (n === 1) {
      return [{ word: candidates[0], score: 0.0, metric: "exact" }];
    }

    if (n <= 200) {
      const scored = new Array(n);
      for (let i = 0; i < n; i++) {
        const guess = candidates[i];
        const buckets = Object.create(null);
        for (let j = 0; j < n; j++) {
          const fb = computeFeedback(guess, candidates[j]);
          buckets[fb] = (buckets[fb] || 0) + 1;
        }
        let entropy = 0;
        for (const key in buckets) {
          const p = buckets[key] / n;
          entropy -= p * Math.log2(p);
        }
        const tieBreaker = countUniqueLetters(guess) * 1e-4;
        scored[i] = { word: guess, score: entropy + tieBreaker };
      }

      scored.sort((a, b) => {
        if (b.score !== a.score) return b.score - a.score;
        return a.word < b.word ? -1 : a.word > b.word ? 1 : 0;
      });

      return scored.slice(0, limit).map((item) => ({
        word: item.word,
        score: Number(item.score.toFixed(2)),
        metric: "bits"
      }));
    }

    const letterFreq = Object.create(null);
    const posFreq = Array.from({ length: 5 }, () => Object.create(null));

    for (let i = 0; i < n; i++) {
      const w = candidates[i];
      const unique = new Set(w);
      unique.forEach((ch) => {
        letterFreq[ch] = (letterFreq[ch] || 0) + 1;
      });
      for (let p = 0; p < 5; p++) {
        const ch = w[p];
        posFreq[p][ch] = (posFreq[p][ch] || 0) + 1;
      }
    }

    const scoredFreq = new Array(n);
    for (let i = 0; i < n; i++) {
      const w = candidates[i];
      let uniqueSum = 0;
      new Set(w).forEach((ch) => {
        uniqueSum += letterFreq[ch] || 0;
      });
      let posSum = 0;
      for (let p = 0; p < 5; p++) {
        posSum += posFreq[p][w[p]] || 0;
      }
      const total = uniqueSum / n + 0.5 * (posSum / n);
      scoredFreq[i] = { word: w, score: total };
    }

    scoredFreq.sort((a, b) => {
      if (b.score !== a.score) return b.score - a.score;
      return a.word < b.word ? -1 : a.word > b.word ? 1 : 0;
    });

    return scoredFreq.slice(0, limit).map((item) => ({
      word: item.word,
      score: Number(item.score.toFixed(2)),
      metric: "freq"
    }));
  }

  function solve(guesses, wordList, topN) {
    const candidates = filterWords(guesses, wordList);
    const suggestions = rankCandidates(candidates, topN || 12);
    return {
      total_matches: candidates.length,
      suggestions: suggestions,
      matches_preview: candidates.slice(0, 100)
    };
  }

  const api = {
    computeFeedback,
    matchesGuess,
    filterWords,
    rankCandidates,
    solve
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  } else {
    global.WordleSolver = api;
  }
})(typeof window !== "undefined" ? window : globalThis);
