from english_words import get_english_words_set

english_words_set = get_english_words_set(['web2'], lower=True)

def interpret_pattern(pattern):
    letters = []
    temp = ''
    for ch in pattern:
        if ch == '?' or ch == '!':
            letters[-1] = (letters[-1][0], ch)
        else:
            letters.append((ch, ' '))
    return letters

def filter_words(patterns):
    words = [w.lower() for w in english_words_set if len(w) == 5 and w.isalpha()]

    must_include = set()
    cannot_include = set()
    greens = {}

    for pattern in patterns:
        letters = interpret_pattern(pattern)
        for i, (ch, mark) in enumerate(letters):
            if mark == '!':  # green
                greens[i] = ch
                must_include.add(ch)
            elif mark == '?':  # yellow
                must_include.add(ch)
            else:  # gray
                cannot_include.add(ch)

    valid_words = []
    for w in words:
        if any(w[i] != greens[i] for i in greens):
            continue
        if not all(ch in w for ch in must_include):
            continue
        for ch in cannot_include:
            if ch in must_include:
                continue
            if ch in w:
                break
        else:
            valid = True
            for pattern in patterns:
                letters = interpret_pattern(pattern)
                for i, (ch, mark) in enumerate(letters):
                    if mark == '?' and w[i] == ch:
                        valid = False
                        break
                if not valid:
                    break
            if valid:
                valid_words.append(w)

    return sorted(set(valid_words))

if __name__ == "__main__":
    patterns = []
    print("Enter patterns like 'b?l?o?at' or '!l!i!m!b!o'. Type 'done' to finish.\n")
    while True:
        inp = input("Enter pattern: ").strip().lower()
        if inp == "done":
            break
        patterns.append(inp)
    sol = filter_words(patterns)
    print(f"\nPossible words ({len(sol)}): {sol[:20]}")
