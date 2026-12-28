"""Whole-word keyword matching shared by the importers and the classification engine."""

import re

# Letters and digits only: "_", "/", "-" and spaces all separate words,
# so "intel_th" and "drm/i915" contain the words "intel" and "i915".
_BEFORE = r"(?<![a-z0-9])"
_AFTER = r"(?![a-z0-9])"


def keyword_pattern(keyword: str) -> str:
    """Regex for a classification keyword, matched as a whole word (case-insensitive).

    - "intel"  matches "Intel", "intel_th"     but not "Intelligence"
    - "driver" matches "driver", "drivers"     but not "drivetrain"
    - "ec"     matches "EC firmware"           but not "check" or "affected"
    - "xe "    (trailing space) matches "Xe graphics" but not "indexes "
    - "core i" (ends in a one-letter word) is a prefix: matches "Core i7"
    - "*dxe"   (leading *) is a suffix: matches the end of a joined name such as "EmmcDxe"
               or "MdeModulePkg" (UEFI module and package names)
    """
    if keyword.startswith("*"):
        return re.escape(keyword[1:]) + _AFTER
    escaped = re.escape(keyword)
    words = keyword.split()
    if keyword.endswith(" ") or (len(words) > 1 and len(words[-1]) == 1):
        return _BEFORE + escaped
    return _BEFORE + escaped + r"(?:s|es)?" + _AFTER


def has_keyword(text: str, keyword: str) -> bool:
    """True if keyword occurs in text as a whole word."""
    return re.search(keyword_pattern(keyword), text, re.IGNORECASE) is not None
