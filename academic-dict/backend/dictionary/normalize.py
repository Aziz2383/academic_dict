"""Language-aware text normalization for search keys.

The same function is used when importing data and when handling a query, so a
user finds a word whatever case or (for Uzbek) script they type it in.
"""

import unicodedata

MAX_QUERY_LENGTH = 100

# All the apostrophe-like characters people type for Uzbek oʻ / gʻ / tutuq belgisi.
_APOSTROPHES = "\u02bb\u02bc\u2018\u2019`\u00b4"

# Uzbek Cyrillic -> Latin (official 1995 alphabet, lowercase).
_UZ_CYR_TO_LAT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "ғ": "g'", "д": "d", "е": "e",
    "ё": "yo", "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k", "қ": "q",
    "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s",
    "т": "t", "у": "u", "ў": "o'", "ф": "f", "х": "x", "ҳ": "h", "ц": "ts",
    "ч": "ch", "ш": "sh", "ъ": "'", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}
_UZ_VOWELS_CYR = set("аеёиоуўэюя")


def _uz_cyrillic_to_latin(text: str) -> str:
    out = []
    for i, ch in enumerate(text):
        # Word-initial or post-vowel "е" is "ye" (e.g. "ер" -> "yer").
        if ch == "е" and (i == 0 or not text[i - 1].isalpha() or text[i - 1] in _UZ_VOWELS_CYR):
            out.append("ye")
        else:
            out.append(_UZ_CYR_TO_LAT.get(ch, ch))
    return "".join(out)


def _turkish_lower(text: str) -> str:
    # Python's str.lower() maps "I" -> "i", which is wrong for Turkish ("I" -> "ı").
    return text.replace("I", "ı").replace("İ", "i").lower()


def normalize(text: str, language: str) -> str:
    """Return the search key for ``text`` in ``language`` (ISO code such as 'en')."""
    text = unicodedata.normalize("NFC", text).strip()
    text = " ".join(text.split())  # collapse whitespace

    if language == "tr":
        return _turkish_lower(text)

    text = text.casefold()

    if language == "uz":
        for ch in _APOSTROPHES:
            text = text.replace(ch, "'")
        return _uz_cyrillic_to_latin(text)

    if language == "ru":
        return text.replace("ё", "е")

    return text


def is_valid_query(text: str) -> bool:
    return 0 < len(text.strip()) <= MAX_QUERY_LENGTH
