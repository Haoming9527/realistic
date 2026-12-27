"""Validate text, labels and JSON fields shared by review logs and reports."""

import re

LABEL = re.compile(r"[A-Za-z0-9_.-]{1,64}")
DIGEST = re.compile("[0-9a-f]{64}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def note(text):
    text = review_text(text)
    require(len(text) <= 400, "Each note needs 1 to 400 characters")
    return text


def review_text(value):
    require(isinstance(value, str) and value.strip(), "Supply nonempty review text")
    return value.strip()


def unique_keys(pairs):
    """Reject duplicate votes or fields at any depth, before JSON can overwrite them."""
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON field: {key}")
        result[key] = value
    return result
