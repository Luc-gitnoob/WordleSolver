from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
from english_words import get_english_words_set
import easyocr
import requests
from io import BytesIO
from PIL import Image

app = Flask(__name__)

english_words_set = get_english_words_set(['web2'], lower=True)

def interpret_pattern(pattern):
    letters = []
    for ch in pattern:
        if ch in ['?', '!']:
            letters[-1] = (letters[-1][0], ch)
        else:
            letters.append((ch, ' '))
    return letters

def filter_words(patterns):
    words = [w.lower() for w in english_words_set if len(w) == 5 and w.isalpha()]
    must_include, cannot_include, greens = set(), set(), {}

    for pattern in patterns:
        letters = interpret_pattern(pattern)
        for i, (ch, mark) in enumerate(letters):
            if mark == '!':
                greens[i] = ch
                must_include.add(ch)
            elif mark == '?':
                must_include.add(ch)
            else:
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

def extract_text_from_image(url):
    reader = easyocr.Reader(['en'])
    response = requests.get(url)
    img = Image.open(BytesIO(response.content))
    result = reader.readtext(img)
    text = " ".join([r[1] for r in result])
    return text

@app.route("/whatsapp", methods=["POST"])
def whatsapp_bot():
    incoming_msg = request.values.get('Body', '').strip()
    media_url = request.values.get('MediaUrl0', None)
    resp = MessagingResponse()
    msg = resp.message()

    if media_url:
        extracted = extract_text_from_image(media_url)
        msg.body(f"OCR detected text:\n{extracted}")
        return str(resp)

    if not incoming_msg:
        msg.body("Send a Wordle pattern like b?l?o?at or a screenshot.")
        return str(resp)

    patterns = [p.strip() for p in incoming_msg.split(',') if p.strip()]
    results = filter_words(patterns)
    if not results:
        msg.body("No matches found.")
    else:
        msg.body(f"Possible words ({len(results)}): {', '.join(results[:10])}")
    return str(resp)

if __name__ == "__main__":
    app.run(debug=True)
