#!/usr/bin/env python3
"""Arabic text-layer quality check shared by extract_pages.py and verify.py.

A PDF whose Arabic font encoding is broken still yields plenty of characters
to pdftotext, but the codepoints are wrong: presentation forms (U+FB50..),
rare combining marks (U+0653..U+065F) and high-stepped superscript letters
(U+06D6..U+06ED) dominate. Fully vocalized text (Quran/hadith) legitimately
uses the common tashkeel (U+064B..U+0652, U+0670 superscript alef, and the
hamza marks U+0654/U+0655), so those are excluded from the suspicious set.
"""
import re

COMMON_TASHKEEL = set(range(0x064B, 0x0653)) | {0x0670, 0x0654, 0x0655}
# Legitimate presentation-form codepoints in Islamic texts: ﴿ ﴾ brackets,
# ﷺ / ﷲ ligatures. Excluded so vocalized religious text is never "garbled".
LEGIT_LIGATURES = {0xFD3E, 0xFD3F, 0xFDFA, 0xFDF2, 0xFDFB}


def _is_suspicious(ch):
    o = ord(ch)
    if (0xFB50 <= o <= 0xFDFF or 0xFE70 <= o <= 0xFEFF) and o not in LEGIT_LIGATURES:
        return True
    if 0x0653 <= o <= 0x065F and o not in COMMON_TASHKEEL:
        return True
    if 0x06D6 <= o <= 0x06ED:
        return True
    return False


def garble_report(text):
    """Return counts/ratios describing how garbled an Arabic text looks."""
    text = text or ""
    total = sum(1 for c in text if not c.isspace())
    arabic = sum(1 for c in text if 0x0621 <= ord(c) <= 0x064A and c != "ـ")
    suspicious = sum(1 for c in text if _is_suspicious(c))
    replacement = text.count("�")
    denom = max(1, total)
    return {
        "total_chars": total,
        "arabic_chars": arabic,
        "suspicious_chars": suspicious,
        "replacement_chars": replacement,
        "suspicious_ratio": suspicious / denom,
        "arabic_ratio": arabic / denom,
    }


def is_garbled(text, suspicious_ratio=0.01):
    """True when a text layer exists (>=200 chars) but looks encoding-broken."""
    rep = garble_report(text)
    if rep["total_chars"] < 200:
        return False
    if rep["replacement_chars"]:
        return True
    return rep["suspicious_ratio"] > suspicious_ratio


def classify_text(text):
    """TEXT_LAYER_CLEAN / TEXT_LAYER_GARBLED / SCANNED for one page sample."""
    pages = (text or "").split("\f")
    cleaned = [len(p.strip()) for p in pages]
    if not any(n >= 200 for n in cleaned):
        return "SCANNED"
    sample = "\n".join(p for p in pages if len(p.strip()) >= 200)
    return "TEXT_LAYER_GARBLED" if is_garbled(sample) else "TEXT_LAYER_CLEAN"
