"""Render Devanagari from an aligned edition without guessing word meanings."""
import html
import unicodedata

# In these edition lines either Hindi or Roman joins two source words.
# Even if one script splits the words, keep a single clickable group in Hindi.
JOINED = {
    ("ghalib-8b037f2243e27acd", 4): 5,   # रहेगा
    ("ghalib-22c0f319486c83f1", 13): 3,  # चारागर
    ("ghalib-22c0f319486c83f1", 18): 4,  # जाओगे
    ("ghalib-d0fdd04bea2f2b2b", 2): 5,   # बे-हिस
    ("ghalib-727f946d1845e66d", 2): 2,   # देवेंगे
    ("ghalib-952083ad090ea71f", 0): 3,   # शहाबुद्दीन
    ("ghalib-bf6b3a40b454d696", 4): 5,   # बे-ताब
    ("ghalib-bf6b3a40b454d696", 7): 2,   # जाएँगे
    ("ghalib-9f63874c5ac3267b", 1): 0,   # रोएँगे
    ("ghalib-9f63874c5ac3267b", 3): 2,   # रह-गुज़र
    ("ghalib-9f63874c5ac3267b", 6): 6,   # बे-पनाह
    ("ghalib-9f63874c5ac3267b", 14): 7,  # बे-वफ़ा
    ("ghalib-8401c833b9936fe0", 2): 5,   # बेज़ार
    ("ghalib-716bfd13c454667f", 16): 5,  # डालेंगे
}
CONNECTORS = {"e", "o", "i", "ए", "ओ", "इ", "ई"}
HYPHENS = "-‐‑"

def esc(value):
    return html.escape(value or "", quote=True)

def spans(line):
    """Find visible word spans using the source tokenizer's character rule."""
    start = None
    for end, c in enumerate(line + " "):
        if unicodedata.category(c)[0] in "LMN" or c == "\u200c":
            if start is None:
                start = end
        elif start is not None:
            yield start, end
            start = None

def reading_spans(line):
    return [(start, end) for start, end in spans(line)
            if not (start and line[start-1] in HYPHENS
                    and end < len(line) and line[end] in HYPHENS
                    and line[start:end].lower() in CONNECTORS)]

def word_button(hindi, roman, meanings):
    meaning = " · ".join(dict.fromkeys(v for v in meanings if v))
    if not meaning:
        return esc(hindi)
    common = ' data-common="true"' if hindi == meaning else ""
    return (f'<button type="button" class="word"{common} aria-controls="meaning" '
            f'aria-expanded="false" data-roman="{esc(roman)}" '
            f'data-hi="{esc(meaning)}">{esc(hindi)}</button>')

def interactive_line(rid, line_no, source_tokens, hindi, roman, glosses):
    """Preserve spelling and punctuation; never shift glosses after an uncertain join."""
    hs, rs = reading_spans(hindi), reading_spans(roman)
    count = len(source_tokens)
    join = JOINED.get((rid, line_no))
    if len(hs) == len(rs) == count:
        join = None
    if not count or len(glosses) != count or any(
            len(seq) != count and (join is None or len(seq) != count - 1)
            for seq in (hs, rs)):
        return esc(hindi), 0
    out, cursor, hi_i, ro_i, n, i = [], 0, 0, 0, 0, 0
    while i < count:
        size = 2 if i == join else 1
        h_size = size - (size == 2 and len(hs) < count)
        r_size = size - (size == 2 and len(rs) < count)
        start, end = hs[hi_i][0], hs[hi_i+h_size-1][1]
        rom_start, rom_end = rs[ro_i][0], rs[ro_i+r_size-1][1]
        values = glosses[i:i+size]
        out.extend([esc(hindi[cursor:start]), word_button(
            hindi[start:end], roman[rom_start:rom_end], values)])
        n += sum(bool(v) for v in values)
        hi_i, ro_i, cursor, i = hi_i+h_size, ro_i+r_size, end, i+size
    out.append(esc(hindi[cursor:]))
    return "".join(out), n
