#!/usr/bin/env python3
"""Shared text, formatting, command, history and stats features for Mitthu.

Kept dependency-free so Linux scripts and the Windows app can import the same
code. All functions are deterministic and operate only on supplied text.
"""
import datetime
import json
import os
import re
import tempfile
import unicodedata

STYLES = [
    ("default", "Default", "Standard formatting"),
    ("formal", "Formal", "Sentence caps + full punctuation"),
    ("casual", "Casual", "Sentence caps + lighter punctuation"),
    ("very_casual", "Very casual", "No caps + no end punctuation"),
    ("excited", "Excited", "Sentence caps + exclamation marks"),
    ("email", "Email", "Formal paragraphs ready to send"),
    ("bullets", "Bullets", "One bullet per sentence"),
]
STYLE_VALUES = {row[0] for row in STYLES}
STYLE_LABELS = {row[0]: row[1] for row in STYLES}

LANGUAGES = [
    ("auto", "Auto (English + Hinglish, Roman)"),
    ("en", "English only"),
    ("hi", "Hindi (Devanagari)"),
    ("hinglish", "Hinglish (Roman)"),
]
LANGUAGE_VALUES = {row[0] for row in LANGUAGES}

# Natural Roman Hinglish overrides for common words where a plain character
# transliteration would not match how people type.
_HINDI_WORDS = {
    "है": "hai", "हैं": "hain", "हूँ": "hoon", "हूं": "hoon", "हू": "hoo",
    "मैं": "main", "मुझे": "mujhe", "मुझको": "mujhko", "मेरा": "mera",
    "मेरी": "meri", "मेरे": "mere", "हम": "hum", "हमें": "humein",
    "हमारा": "hamara", "हमारी": "hamari", "हमारे": "hamare", "तू": "tu",
    "तुम": "tum", "तुम्हें": "tumhein", "तुम्हारा": "tumhara",
    "तुम्हारी": "tumhari", "तुम्हारे": "tumhare", "आप": "aap",
    "आपको": "aapko", "आपका": "aapka", "आपकी": "aapki", "आपके": "aapke",
    "वह": "woh", "वो": "wo", "वे": "ve", "यह": "yeh", "ये": "ye",
    "यहाँ": "yahan", "यहां": "yahan", "वहाँ": "wahan", "वहां": "wahan",
    "कहाँ": "kahan", "कहां": "kahan", "क्या": "kya", "क्यों": "kyon",
    "कैसे": "kaise", "कैसा": "kaisa", "कैसी": "kaisi", "कब": "kab",
    "कौन": "kaun", "कितना": "kitna", "कितनी": "kitni", "कितने": "kitne",
    "नहीं": "nahi", "नही": "nahi", "ना": "na", "हाँ": "haan", "हां": "haan",
    "जी": "ji", "भी": "bhi", "तो": "to", "पर": "par", "लेकिन": "lekin",
    "मगर": "magar", "और": "aur", "या": "ya", "का": "ka", "की": "ki",
    "के": "ke", "को": "ko", "से": "se", "में": "mein", "मे": "me",
    "तक": "tak", "लिए": "liye", "एक": "ek", "दो": "do", "तीन": "teen",
    "चार": "char", "पाँच": "paanch", "पांच": "paanch", "कल": "kal",
    "आज": "aaj", "परसों": "parson", "सुबह": "subah", "शाम": "shaam",
    "रात": "raat", "दिन": "din", "अभी": "abhi", "फिर": "phir",
    "जब": "jab", "तब": "tab", "अगर": "agar", "साथ": "saath",
    "बाद": "baad", "पहले": "pehle", "बहुत": "bahut", "थोड़ा": "thoda",
    "थोड़ी": "thodi", "थोड़े": "thode", "अच्छा": "accha", "अच्छी": "acchi",
    "अच्छे": "acche", "ठीक": "theek", "हाँजी": "haanji",
    "कर": "kar", "करना": "karna", "करता": "karta", "करती": "karti",
    "करते": "karte", "किया": "kiya", "करूँ": "karoon", "करूंगा": "karunga",
    "हो": "ho", "होना": "hona", "होता": "hota", "होती": "hoti",
    "होते": "hote", "हुआ": "hua", "हुई": "hui", "हुए": "hue",
    "था": "tha", "थी": "thi", "थे": "the",
    "मिल": "mil", "मिलना": "milna", "मिलता": "milta", "मिलती": "milti",
    "मिलते": "milte", "जा": "ja", "जाना": "jana", "जाता": "jata",
    "जाती": "jati", "जाते": "jate", "आ": "aa", "आना": "aana",
    "आता": "aata", "आती": "aati", "आते": "aate", "दे": "de",
    "देना": "dena", "देता": "deta", "देती": "deti", "देते": "dete",
    "दिया": "diya", "ले": "le", "लेना": "lena", "लेता": "leta",
    "लेती": "leti", "लेते": "lete", "लिया": "liya", "देख": "dekh",
    "देखना": "dekhna", "देखता": "dekhta", "देखती": "dekhti",
    "देखते": "dekhte", "बोल": "bol", "बोलना": "bolna", "बोलता": "bolta",
    "बोलती": "bolti", "बोलते": "bolte", "सुन": "sun", "सुनना": "sunna",
    "सुनता": "sunta", "सुनती": "sunti", "सुनते": "sunte", "समझ": "samajh",
    "समझना": "samajhna", "समझता": "samajhta", "समझती": "samajhti",
    "समझते": "samajhte", "लिख": "likh", "लिखना": "likhna",
    "लिखता": "likhta", "लिखती": "likhti", "लिखते": "likhte",
    "पढ़": "padh", "पढ़ना": "padhna", "पढ़ता": "padhta",
    "पढ़ती": "padhti", "पढ़ते": "padhte", "रह": "rah", "रहना": "rehna",
    "रहता": "rehta", "रहती": "rehti", "रहते": "rehte", "चल": "chal",
    "चलना": "chalna", "चलता": "chalta", "चलती": "chalti",
    "चलते": "chalte", "बन": "ban", "बनना": "banna", "बनता": "banta",
    "बनती": "banti", "बनते": "bante", "बनाना": "banana", "सक": "sak",
    "सकना": "sakna", "सकता": "sakta", "सकती": "sakti", "सकते": "sakte",
    "चाह": "chah", "चाहना": "chahna", "चाहता": "chahta",
    "चाहती": "chahti", "चाहते": "chahte", "कह": "kah", "कहना": "kehna",
    "कहता": "kehta", "कहती": "kehti", "कहते": "kehte", "जान": "jaan",
    "जानना": "janna", "जानता": "janta", "जानती": "janti",
    "जानते": "jante", "रख": "rakh", "रखना": "rakhna", "रखता": "rakhta",
    "रखती": "rakhti", "रखते": "rakhte", "बता": "bata", "बताना": "batana",
    "बताता": "batata", "बताती": "batati", "बताते": "batate", "लग": "lag",
    "लगना": "lagna", "लगता": "lagta", "लगती": "lagti", "लगते": "lagte",
    "नमस्ते": "namaste", "नमस्कार": "namaskar", "धन्यवाद": "dhanyavad",
    "शुक्रिया": "shukriya", "माफ़": "maaf", "माफ": "maaf",
    "कृपया": "kripya", "बिल्कुल": "bilkul", "काम": "kaam",
    "किताब": "kitaab", "मोबाइल": "mobile", "इंटरनेट": "internet",
    "मीटिंग": "meeting", "ऑफिस": "office", "टाइम": "time",
    "फोन": "phone", "मैसेज": "message", "ईमेल": "email",
    "वीडियो": "video", "फोटो": "photo", "पैसे": "paise",
    "रुपये": "rupaye", "घर": "ghar", "बाजार": "bazaar",
    "दोस्त": "dost", "परिवार": "parivar", "लोग": "log", "बात": "baat",
    "चीज़": "cheez", "जरूरत": "zaroorat", "मदद": "madad",
    "मैसेज करो": "message karo", "कॉल": "call", "डॉक्यूमेंट": "document",
    "रिपोर्ट": "report", "प्रोजेक्ट": "project", "कंपनी": "company",
    "बिजनेस": "business", "कस्टमर": "customer", "पेमेंट": "payment",
    "अकाउंट": "account", "पासवर्ड": "password", "सर्वर": "server",
    "वेबसाइट": "website", "एप्लिकेशन": "application", "डेटा": "data",
    "फाइल": "file", "फोल्डर": "folder", "कंप्यूटर": "computer",
    "लैपटॉप": "laptop", "चार्जर": "charger", "बैटरी": "battery",
    "ट्रेन": "train", "फ्लाइट": "flight", "होटल": "hotel",
    "बुकिंग": "booking", "गेस्ट": "guest", "रूम": "room",
    "फॉर्मल": "formal", "कैज़ुअल": "casual", "कैजुअल": "casual",
    "एक्साइटेड": "excited", "बुलेट्स": "bullets", "ट्रांसलेट": "translate",
}
_HINDI_WORDS = {unicodedata.normalize("NFC", k): v for k, v in _HINDI_WORDS.items()}

_DEV_VOWELS = {
    "अ": "a", "आ": "a", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u",
    "ऋ": "ri", "ॠ": "ri", "ऌ": "li", "ए": "e", "ऐ": "ai", "ओ": "o",
    "औ": "au", "ऑ": "o", "ऍ": "e", "ऎ": "e", "ऒ": "o",
}
_DEV_MATRAS = {
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u", "ृ": "ri",
    "ॄ": "ri", "ॢ": "li", "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "ॉ": "o", "ॅ": "e", "ॆ": "e", "ॊ": "o", "ऺ": "", "ऻ": "o",
}
_DEV_CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh",
    "ष": "sh", "स": "s", "ह": "h",
    "क़": "q", "ख़": "kh", "ग़": "g", "ज़": "z", "ड़": "r",
    "ढ़": "rh", "फ़": "f", "य़": "y", "ळ": "l",
}
# Nukta forms for scripts where NFC does not compose the pair.
_DEV_NUKTA = {
    "क": "q", "ख": "kh", "ग": "g", "ज": "z", "ड": "r", "ढ": "rh",
    "फ": "f", "य": "y",
}
_DEV_SIGNS = {"ं": "n", "ँ": "n", "ः": "h", "ऽ": "", "्": ""}
_DEV_DIGITS = {"०": "0", "१": "1", "२": "2", "३": "3", "४": "4",
               "५": "5", "६": "6", "७": "7", "८": "8", "९": "9"}

# Devanagari letters/signs/digits, excluding danda (U+0964) and double danda.
_WORD_RE = re.compile(r"[\u0900-\u0963\u0966-\u097f]+")

# Characters for which an inherent "a" is normally dropped at word end.
_WORD_FINAL_KEEP_A = set()


def _translit_word(word):
    word = unicodedata.normalize("NFC", word)
    known = _HINDI_WORDS.get(word)
    if known:
        return known
    out = []
    i = 0
    n = len(word)
    while i < n:
        ch = word[i]
        if ch in _DEV_CONSONANTS:
            base = _DEV_CONSONANTS[ch]
            after = i + 1
            if after < n and word[after] == "\u093c":  # combining nukta
                base = _DEV_NUKTA.get(ch, base)
                after += 1
            nxt = word[after] if after < n else ""
            if nxt == "्":
                out.append(base)
                i = after + 1
                continue
            if nxt in _DEV_MATRAS:
                out.append(base + _DEV_MATRAS[nxt])
                i = after + 1
                continue
            # Word-final inherent 'a' is normally dropped in Hindi speech.
            if after == n and ch not in _WORD_FINAL_KEEP_A:
                out.append(base)
            else:
                out.append(base + "a")
            i = after
        elif ch in _DEV_VOWELS:
            out.append(_DEV_VOWELS[ch])
            i += 1
        elif ch in _DEV_MATRAS:
            out.append(_DEV_MATRAS[ch])
            i += 1
        elif ch in _DEV_SIGNS:
            if ch in ("ं", "ँ"):
                out.append("n")
            elif ch == "ः":
                out.append("h")
            i += 1
        elif ch in _DEV_DIGITS:
            out.append(_DEV_DIGITS[ch])
            i += 1
        elif ch == "\u093c":
            # Standalone combining nukta after an unknown base.
            i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def romanize_devanagari(text):
    """Convert Devanagari runs to natural Roman Hinglish; leave other text alone."""
    if not text:
        return text
    text = unicodedata.normalize("NFC", text)
    if not any("\u0900" <= ch <= "\u097f" for ch in text):
        return text
    result = _WORD_RE.sub(lambda m: _translit_word(m.group(0)), text)
    result = result.replace("॥", ".").replace("।", ".")
    result = re.sub(r"[ \t]+", " ", result)
    result = re.sub(r"\s+([,.;:!?])", r"\1", result)
    return result.strip()


def normalize_style(value):
    v = (value or "default").strip().lower()
    return v if v in STYLE_VALUES else "default"


def normalize_language(value):
    v = (value or "auto").strip().lower()
    aliases = {
        "": "auto", "hi-in": "hi", "en-in": "en", "hinglish": "hinglish",
        "hindi": "hi", "english": "en", "auto": "auto",
        "roman": "hinglish", "roman_hinglish": "hinglish",
    }
    v = aliases.get(v, v)
    return v if v in LANGUAGE_VALUES else "auto"


def language_for_whisper(value):
    v = normalize_language(value)
    return {"en": "en", "hi": "hi"}.get(v, "auto")


def uses_roman_output(value):
    """True for every mode except explicit Hindi (Devanagari) mode."""
    return normalize_language(value) != "hi"


def romanize_for_mode(text, mode="auto"):
    if not text or not uses_roman_output(mode):
        return text
    return romanize_devanagari(text)


def _sentence_caps(text):
    return re.sub(
        r"(^|[.!?]\s+|\n+)(\s*[a-z])",
        lambda m: m.group(1) + m.group(2).upper(),
        text,
    )


def _clean_spacing(text):
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"([,;:])(?=[^\s,.;:!?])", r"\1 ", text)
    text = re.sub(r"\.{2,}", ".", text)
    text = re.sub(r"!{2,}", "!", text)
    text = re.sub(r"\?{2,}", "?", text)
    return text.strip()


def apply_style(text, style):
    """Apply a spoken/writing style deterministically. Never translates."""
    if not text:
        return text
    style = normalize_style(style)
    t = _clean_spacing(text.replace("\r\n", "\n").replace("\r", "\n"))
    if style == "default":
        return t

    # Common pronoun capitalization in English/Hinglish dictation.
    t = re.sub(r"\bi\b", "I", t)
    if style in ("formal", "email"):
        t = _sentence_caps(t)
        t = re.sub(r"\s+", " ", t).strip()
        t = re.sub(r";\s*", ". ", t)
        t = re.sub(r"\.{3,}", ".", t)
        if t and t[-1] not in ".!?":
            t += "."
        if style == "email":
            t = re.sub(r"^[!?.,\s]+", "", t)
        return t
    if style == "casual":
        t = _sentence_caps(t)
        t = re.sub(r";\s*", ", ", t)
        t = re.sub(r",{2,}", ",", t)
        t = re.sub(r"\s+,\s*", ", ", t)
        return re.sub(r"\s+", " ", t).strip()
    if style == "very_casual":
        t = t.lower()
        t = re.sub(r"[.!?]+\s*$", "", t).strip()
        t = re.sub(r";\s*", ", ", t)
        return re.sub(r"\s+", " ", t).strip()
    if style == "excited":
        t = _sentence_caps(t)
        t = re.sub(r"\.(?=\s|$)", "!", t)
        t = re.sub(r"!{2,}", "!", t)
        if t and t[-1] not in "!?":
            t += "!"
        return re.sub(r"\s+", " ", t).strip()
    if style == "bullets":
        t = _sentence_caps(t)
        parts = [
            p.strip(" -")
            for p in re.split(r"(?<=[.!?])\s+|\n+|;\s*", t)
            if p.strip(" -")
        ]
        if len(parts) == 1 and "," in t:
            comma_parts = [p.strip() for p in re.split(r",\s+", t) if p.strip()]
            if len(comma_parts) >= 3:
                parts = comma_parts
        parts = [re.sub(r"[.!?]+$", "", p) for p in parts]
        return "\n".join("- " + p for p in parts if p)
    return text


def read_lines(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return [ln.strip() for ln in f if ln.strip()]
    except OSError:
        return []


def write_private(path, text):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(
        prefix=os.path.basename(path) + ".", suffix=".tmp", dir=d or "."
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, path)
    finally:
        try:
            if os.path.exists(tmp):
                os.unlink(tmp)
        except OSError:
            pass


def read_snippets(path):
    """Read snippets.txt lines formatted as `trigger => expansion`."""
    out = []
    for ln in read_lines(path):
        if "=>" not in ln or ln.startswith("#"):
            continue
        trigger, expansion = ln.split("=>", 1)
        trigger, expansion = trigger.strip(), expansion.strip()
        if trigger and expansion and len(trigger) <= 60:
            out.append({"trigger": trigger, "expansion": expansion})
    return out


def write_snippets(path, snippets):
    lines = []
    seen = set()
    for row in snippets:
        trigger = str(row.get("trigger", "")).strip()
        expansion = str(row.get("expansion", "")).strip()
        if not trigger or not expansion or len(trigger) > 60:
            continue
        key = trigger.lower()
        if key in seen:
            continue
        seen.add(key)
        lines.append(f"{trigger} => {expansion}")
    write_private(path, "\n".join(lines) + ("\n" if lines else ""))


def expand_snippets(text, snippets):
    if not text or not snippets:
        return text
    # Build one combined pattern so an expansion can never trigger another
    # snippet recursively. Longest trigger wins at each position.
    mapping = {}
    for row in snippets:
        trigger = str(row.get("trigger", "")).strip()
        expansion = row.get("expansion", "")
        if trigger and trigger not in mapping:
            mapping[trigger] = expansion
    if not mapping:
        return text
    ordered = sorted(mapping, key=len, reverse=True)
    pattern = re.compile(
        r"(?<!\w)(?:" + "|".join(re.escape(t) for t in ordered) + r")(?!\w)",
        re.IGNORECASE,
    )
    lower_map = {k.lower(): v for k, v in mapping.items()}

    def replace(match):
        return lower_map.get(match.group(0).lower(), match.group(0))

    return pattern.sub(replace, text)


def apply_replacements(text, pairs):
    if not text or not pairs:
        return text
    ordered = sorted(
        [(str(s), str(d)) for s, d in pairs if str(s)],
        key=lambda row: len(row[0]),
        reverse=True,
    )
    for src, dst in ordered:
        flags = re.IGNORECASE if src == src.lower() else 0
        try:
            pat = re.compile(r"(?<!\w)" + re.escape(src) + r"(?!\w)", flags)
            text = pat.sub(lambda _m, d=dst: d, text)
        except re.error:
            pass
    return text


def apply_dictionary(text, words):
    """Restore exact capitalization for dictionary words that have capitals."""
    if not text or not words:
        return text
    cleaned = []
    seen = set()
    for word in words:
        word = str(word).strip()
        key = word.lower()
        if not word or key in seen or len(word) < 2 or word.islower():
            continue
        seen.add(key)
        cleaned.append(word)
    for word in sorted(cleaned, key=len, reverse=True):
        pattern = re.compile(r"(?<!\w)" + re.escape(word) + r"(?!\w)", re.IGNORECASE)
        text = pattern.sub(lambda _m, w=word: w, text)
    return text


# Spoken command parsing -----------------------------------------------------
_COMMANDS = [
    ("undo", [
        r"undo (?:that|this|last(?: dictation)?)",
        r"undo karo",
        r"last dictation (?:undo|hatao)",
    ]),
    ("formal", [
        r"make (?:it|this|the text)?\s*formal",
        r"formal karo", r"formal mein likho", r"formal bana do",
    ]),
    ("casual", [
        r"make (?:it|this)\s*casual",
        r"casual karo", r"casual mein likho",
    ]),
    ("very_casual", [
        r"make (?:it|this)\s*very casual",
        r"very casual karo", r"very casual mein likho",
    ]),
    ("excited", [
        r"make (?:it|this)\s*excited",
        r"excited karo", r"excited mein likho",
    ]),
    ("bullets", [
        r"make (?:it|this)\s*(?:a\s+)?(?:list|bullets)",
        r"turn (?:it|this) into (?:a\s+)?(?:list|bullets)",
        r"bullet points",
        r"(?:list|bullets) bana do",
        r"(?:list|bullets) mein badlo",
    ]),
    ("email", [
        r"make (?:it|this)\s*(?:an\s+)?email",
        r"write (?:it|this) as (?:an\s+)?email",
        r"email likho", r"email bana do",
    ]),
    ("fix_grammar", [
        r"fix (?:the\s+)?grammar",
        r"polish (?:it|this)?",
        r"grammar (?:fix karo|theek karo|thik karo)",
    ]),
    ("shorten", [
        r"shorten (?:it|this)",
        r"make (?:it|this)\s*shorter",
        r"chhota karo", r"chota karo",
    ]),
    ("translate_hindi", [
        r"translate (?:it|this)?\s*(?:to|in|into)\s*hindi",
        r"hindi mein (?:translate karo|badlo)",
        r"hindi mein likho",
    ]),
    ("translate_english", [
        r"translate (?:it|this)?\s*(?:to|in|into)\s*english",
        r"english mein (?:translate karo|badlo)",
        r"english mein likho",
    ]),
]
_COMMAND_PATTERNS = [
    (
        name,
        re.compile(
            r"^\s*" + pat +
            r"(?=\s*(?:[,:;\-\u2013\u2014]\s*|\s+|$))",
            re.I,
        ),
    )
    for name, pats in _COMMANDS
    for pat in pats
]
_COMMAND_PREFIX = re.compile(
    r"^\s*(?:hey\s+)?(?:mitthu\s+)?command(?:\s*[,:;\-]\s*|\s+)", re.I
)


def parse_command(text):
    """Return (command, remainder) if the dictation starts with a voice command.

    A bare command has an empty remainder and acts on the previous dictation
    where the platform supports it.
    """
    raw = (text or "").strip()
    raw = _COMMAND_PREFIX.sub("", raw, count=1).strip()
    for name, pattern in _COMMAND_PATTERNS:
        m = pattern.match(raw)
        if m:
            remainder = raw[m.end():].strip()
            remainder = re.sub(r"^[,:;\-\u2013\u2014]\s*", "", remainder)
            return name, remainder
    return None, raw


def command_instruction(command, base_style=None):
    """Return a cloud prompt instruction for commands needing language AI."""
    return {
        "formal": "Rewrite the text in a formal, polished tone; keep the same language and meaning.",
        "casual": "Rewrite the text in a relaxed casual tone; keep the same language and meaning.",
        "very_casual": "Rewrite the text in a very casual lowercase chat tone; keep the same language and meaning.",
        "excited": "Rewrite the text with an excited tone and exclamation marks; keep the same language and meaning.",
        "bullets": "Format the text as a short bulleted list; keep the same language and meaning.",
        "email": "Format the text as a concise, ready-to-send email; keep the same language and meaning.",
        "fix_grammar": "Fix grammar, punctuation and casing without changing meaning or language.",
        "shorten": "Make the text shorter while preserving the key meaning and language.",
        "translate_hindi": "Translate the text into Hindi in Devanagari script.",
        "translate_english": "Translate the text into natural English.",
    }.get(command)


def _remove_fillers_and_stutters(text):
    text = re.sub(
        r"(?iu)(?<![\w])(?:um+|uh+|erm+|mmm+|hmm+)(?![\w])[,.!?…]*",
        " ",
        text,
    )
    text = re.sub(
        r"(?iu)(?<![\w])([\w]+)(?:,\s*\1){2,}(?![\w])",
        r"\1",
        text,
    )
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    return text


_CONTRACTIONS = {
    "dont": "don't", "cant": "can't", "wont": "won't", "doesnt": "doesn't",
    "didnt": "didn't", "isnt": "isn't", "wasnt": "wasn't", "werent": "weren't",
    "couldnt": "couldn't", "shouldnt": "shouldn't", "wouldnt": "wouldn't",
    "thats": "that's", "whats": "what's", "im": "I'm", "ive": "I've",
    "ill": "I'll", "id": "I'd", "youre": "you're", "theyre": "they're",
}


def fix_grammar_local(text):
    if not text:
        return text
    t = _remove_fillers_and_stutters(text)
    t = _clean_spacing(t)
    t = re.sub(
        r"(?iu)(?<!\w)(" + "|".join(re.escape(k) for k in _CONTRACTIONS) + r")(?!\w)",
        lambda m: _CONTRACTIONS[m.group(1).lower()],
        t,
    )
    t = re.sub(r"\bi\b", "I", t)
    t = _sentence_caps(t)
    if t and t[-1] not in ".!?":
        t += "."
    return re.sub(r"\s+", " ", t).strip()


def shorten_local(text):
    """Conservative offline shortening: drop fillers, intensifiers, repeats."""
    if not text:
        return text
    t = _remove_fillers_and_stutters(text)
    # Remove filler phrases and intensifiers that add no factual content.
    t = re.sub(
        r"(?iu)(?<!\w)(?:you know|i mean|kind of|sort of|basically|actually|"
        r"really|simply|just|very)(?!\w)[,\s]*",
        " ",
        t,
    )
    t = re.sub(r"(?iu)\b(\w+)(?:\s+\1\b)+", r"\1", t)
    t = _clean_spacing(t)
    t = re.sub(r"\s+", " ", t).strip()
    if not t:
        return text.strip()
    if t[-1] not in ".!?":
        t += "."
    return t


def rewrite_text(text, command):
    """Deterministic offline rewrite. Returns None when language AI is needed."""
    if text is None:
        return None
    command = (command or "").strip().lower()
    text = (text or "").strip()
    if not text:
        return ""
    if command in ("formal", "casual", "very_casual", "excited", "bullets", "email"):
        return apply_style(text, command)
    if command == "fix_grammar":
        return fix_grammar_local(text)
    if command == "shorten":
        return shorten_local(text)
    return None


def command_requires_ai(command):
    return command in ("translate_hindi", "translate_english")


def process_dictation(text, mode="auto", style="default", snippets=None,
                      replacements=None, words=None):
    """Full deterministic text pipeline used after STT/polish and before insertion."""
    if not text:
        return ""
    out = unicodedata.normalize("NFC", text)
    out = romanize_for_mode(out, mode)
    out = apply_replacements(out, replacements or [])
    out = expand_snippets(out, snippets or [])
    out = apply_dictionary(out, words or [])
    out = apply_style(out, style)
    return out.strip()


def word_count(text):
    return len([w for w in re.split(r"\s+", (text or "").strip()) if w])


# History and stats ----------------------------------------------------------
def _today(now=None):
    if now is None:
        now = datetime.datetime.now()
    if isinstance(now, (int, float)):
        now = datetime.datetime.fromtimestamp(now)
    return now.date().isoformat() if hasattr(now, "date") else str(now)[:10]


def read_json(path, fallback):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, type(fallback)):
            return data
    except (OSError, ValueError):
        pass
    return fallback


def append_history(path, text, words=0, duration_secs=0.0, mode="auto",
                   style="default", app="", save_text=True, limit=100, now=None):
    rows = read_json(path, [])
    if now is None:
        when = datetime.datetime.now()
    elif isinstance(now, (int, float)):
        when = datetime.datetime.fromtimestamp(now)
    else:
        when = now
    words = int(words or word_count(text))
    duration = float(duration_secs or 0)
    entry = {
        "ts": when.strftime("%Y-%m-%d %H:%M:%S"),
        "words": words,
        "seconds": round(duration, 2),
        "wpm": int(round(words / max(duration, 1.0) * 60)),
        "mode": mode,
        "style": style,
        "app": app[:80],
    }
    if save_text:
        entry["text"] = text
    rows.append(entry)
    write_private(path, json.dumps(rows[-limit:], ensure_ascii=False, indent=2))
    return entry


def update_stats(path, words, duration_secs=0.0, now=None, app=""):
    stats = read_json(path, {})
    words = int(words or 0)
    duration = float(duration_secs or 0)
    stats["total_words"] = int(stats.get("total_words", 0)) + words
    stats["sessions"] = int(stats.get("sessions", 0)) + 1
    stats["total_seconds"] = round(float(stats.get("total_seconds", 0)) + duration, 2)
    wpm = int(round(words / max(duration, 1.0) * 60)) if words else 0
    if wpm:
        stats["best_wpm"] = max(int(stats.get("best_wpm", 0)), wpm)
    day = _today(now)
    days = stats.get("days") if isinstance(stats.get("days"), dict) else {}
    days[day] = int(days.get(day, 0)) + words
    stats["days"] = days
    stats["last_app"] = app[:80]
    write_private(path, json.dumps(stats, ensure_ascii=False, indent=2))
    return stats


def streak_days(stats, now=None):
    days = stats.get("days") if isinstance(stats, dict) else None
    if not isinstance(days, dict):
        return 0
    try:
        day = datetime.date.fromisoformat(_today(now))
    except ValueError:
        return 0
    # A streak stays alive if the last dictation was yesterday and today has
    # not started yet.
    if day.isoformat() not in days:
        day = day - datetime.timedelta(days=1)
    count = 0
    while days.get(day.isoformat(), 0) > 0:
        count += 1
        day -= datetime.timedelta(days=1)
    return count


def summarize_stats(stats):
    stats = stats or {}
    total = int(stats.get("total_words", 0))
    sessions = int(stats.get("sessions", 0))
    secs = float(stats.get("total_seconds", 0))
    avg_wpm = int(round(total / max(secs, 1.0) * 60)) if total else 0
    lines = [
        f"Words dictated: {total}",
        f"Sessions: {sessions}",
        f"Average speed: {avg_wpm} WPM",
        f"Best speed: {int(stats.get('best_wpm', 0))} WPM",
        f"Day streak: {streak_days(stats)}",
    ]
    return "\n".join(lines)


def format_history(rows, limit=20):
    if not rows:
        return "No dictations yet."
    lines = []
    for row in rows[-limit:][::-1]:
        when = str(row.get("ts", ""))[5:16]
        words = row.get("words", 0)
        text = row.get("text", "(history text off)")
        if len(text) > 90:
            text = text[:87] + "…"
        lines.append(f"{when} · {words} words · {text}")
    return "\n".join(lines)


def clear_history(path):
    write_private(path, "[]\n")
