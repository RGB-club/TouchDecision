"""What Jev gets to see: text, values and one image. No TouchDesigner here."""

import hashlib
import json
import math

MIN_SIDE, MAX_SIDE = 280, 1568      # Jev rejects images outside this range


def table_state(rows):
    """Two columns become key/value pairs, anything else stays a list of rows."""
    rows = [[str(cell) for cell in row] for row in rows]
    if rows and all(len(row) == 2 for row in rows):
        return {key: value for key, value in rows}
    return rows


def rounded(values, precision=3):
    """Channel values ready for JSON; NaN and infinity are left out."""
    return {name: round(float(v), int(precision)) for name, v in values.items()
            if math.isfinite(float(v))}


def build(context="", text=None, values=None, image_key=None):
    state = {}
    if str(context or "").strip():
        state["context"] = str(context).strip()
    if text:
        state["text"] = text
    if values:
        state["values"] = values
    if image_key:
        state["image"] = image_key
    return state


def fingerprint(*parts):
    """Same parts, same string. Bytes are allowed (images)."""
    digest = hashlib.sha256()
    for part in parts:
        raw = part if isinstance(part, bytes) else json.dumps(
            part, sort_keys=True, ensure_ascii=False).encode("utf-8", "replace")
        digest.update(b"%d:" % len(raw) + raw)
    return digest.hexdigest()


def values_changed(old, new, threshold):
    """True when a channel came, went or moved by at least the threshold."""
    if old is None or old.keys() != new.keys():
        return True
    return any(old[k] != new[k] and abs(old[k] - new[k]) >= threshold for k in new)


def image_size(width, height, longest):
    """Size to send, and where the picture sits in it.

    Returns (w, h, rect); rect is (left, bottom, width, height) as fractions.
    The picture keeps its aspect. A short side under Jev's minimum is padded.
    """
    width, height = max(int(width), 1), max(int(height), 1)
    longest = min(max(int(longest), MIN_SIDE), MAX_SIDE)
    scale = longest / max(width, height)
    inner_w, inner_h = max(round(width * scale), 1), max(round(height * scale), 1)
    w, h = max(inner_w, MIN_SIDE), max(inner_h, MIN_SIDE)
    return w, h, ((w - inner_w) / 2 / w, (h - inner_h) / 2 / h, inner_w / w, inner_h / h)
