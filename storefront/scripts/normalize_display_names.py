"""Conservative shopper-facing display name cleanup.

Source labels are never edited: the pinned H&M catalog uses a denim range
marker written as &DENIM, &denim, &Denim, & Denim and plus variants. It looks
like a collection prefix, so this is display-only normalization rather than a
claim that the underlying brand data are incorrect.
"""
from __future__ import annotations

import re

_DENIM_MARKER = re.compile(r"^&\s*denim(?P<plus>\+?)(?=\s|$)", re.IGNORECASE)
# Only the two additional malformed leading patterns actually observed in
# the pinned source. Do not strip arbitrary leading ampersands.
_FUSED_DENIM_SKINNY = re.compile(r"^&denimskinny(?=\s|$)", re.IGNORECASE)
_ABBREVIATED_DENIM = re.compile(r"^&den(?=\s+vintage\s+strt\s+ankle\s+trash$)", re.IGNORECASE)

def clean_display_name(name: str | None, product_type: str | None = None) -> str:
    """Normalize audited denim prefix spellings; keep all remaining text.

    Preserve plus-range designation, internal punctuation, casing and spaces.
    Unrecognized future leading ampersands are left unchanged rather than
    removed indiscriminately. Empty names use an explicit type fallback, but
    no empty names were observed in the current source.
    """
    text = (name or "").strip()
    if not text:
        fallback = (product_type or "").strip()
        return fallback if fallback and fallback.casefold() != "unknown" else "Product"
    match = _DENIM_MARKER.match(text)
    if match:
        return ("Denim" + match["plus"] + " " + text[match.end():].lstrip()).rstrip()
    if _FUSED_DENIM_SKINNY.match(text):
        return _FUSED_DENIM_SKINNY.sub("Denim Skinny", text, count=1)
    if _ABBREVIATED_DENIM.match(text):
        return _ABBREVIATED_DENIM.sub("Denim", text, count=1)
    return text
