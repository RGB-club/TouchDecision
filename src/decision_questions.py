"""Questions: parsing, validation and the form Jev expects. No TouchDesigner here."""

import re

TYPES = ("noul", "choice", "score", "box")
PRESENCE = "__present"          # suffix of the hidden yes/no question of a Box
MAX_OPTIONS = 255
OFF = ("0", "off", "false", "no")


class QuestionError(ValueError):
    """The question set cannot be sent. The message is for the user."""


def channel_name(text):
    """'Small group!' -> 'small_group': safe in a channel name."""
    text = re.sub(r"[\s\-/]+", "_", str(text).strip().lower())
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9_]", "", text)).strip("_")


def parse_options(text):
    return [part.strip() for part in re.split(r"[,\n]", str(text or "")) if part.strip()]


def _number(value, default, what):
    if value is None or str(value).strip() == "":
        return default
    try:
        return float(value)
    except ValueError:
        raise QuestionError("%s is not a number: %s" % (what, value))


def question(name, type="noul", instructions="", options="", threshold=None,
             hysteresis=None, active=True):
    """One question as a dict. Raises QuestionError when it cannot work."""
    safe = channel_name(name)
    if not safe:
        raise QuestionError("a question has no name")
    kind = str(type).strip().lower()
    if kind not in TYPES:
        raise QuestionError("%s: type must be one of %s" % (safe, ", ".join(TYPES)))
    instructions = str(instructions or "").strip()
    if not instructions:
        raise QuestionError("%s: the question text is empty" % safe)
    labels = parse_options(options) if kind in ("choice", "score") else []
    keys = [channel_name(label) for label in labels]
    if kind in ("choice", "score"):
        what = "options" if kind == "choice" else "levels"
        if len(labels) < 2:
            raise QuestionError("%s: needs at least two %s" % (safe, what))
        if len(labels) > MAX_OPTIONS:
            raise QuestionError("%s: at most %d %s" % (safe, MAX_OPTIONS, what))
        if not all(keys) or len(set(keys)) != len(keys):
            raise QuestionError("%s: the %s need different names made of letters "
                                "or digits" % (safe, what))
    return {"name": safe, "type": kind, "instructions": instructions,
            "labels": labels, "keys": keys,
            "threshold": _number(threshold, 0.5, safe + " threshold"),
            "hysteresis": max(_number(hysteresis, 0.05, safe + " hysteresis"), 0.0),
            "active": str(active).strip().lower() not in OFF}


def from_rows(rows):
    """Questions from a table with a header row: name, type, instructions, ..."""
    rows = [[str(cell) for cell in row] for row in rows]
    if not rows:
        raise QuestionError("the questions table is empty")
    header = [cell.strip().lower() for cell in rows[0]]
    missing = [col for col in ("name", "type", "instructions") if col not in header]
    if missing:
        raise QuestionError("the questions table needs a header row with: " + ", ".join(missing))
    known = ("name", "type", "instructions", "options", "threshold", "hysteresis", "active")
    out = []
    for row in rows[1:]:
        cells = {col: value for col, value in zip(header, row) if col in known}
        if any(value.strip() for value in cells.values()):
            if not cells.get("active", "1").strip():
                cells["active"] = "1"
            out.append(question(**cells))
    return out


def supports_box(model):
    """Box needs Jev 1.14. Unknown names pass: the provider decides."""
    match = re.search(r"jev-(\d+)\.(\d+)", str(model))
    return not match or (int(match.group(1)), int(match.group(2))) >= (1, 14)


def validate(questions, images=False, model=""):
    """The active questions, or QuestionError."""
    active = [q for q in questions if q["active"]]
    if not active:
        raise QuestionError("there is no active question")
    names = [q["name"] for q in active]
    for name in names:
        if names.count(name) > 1:
            raise QuestionError("two questions are called %s" % name)
    for q in active:
        if q["type"] == "box":
            if not images:
                raise QuestionError("%s: Box needs Enable Images on the Danger Zone page" % q["name"])
            if not supports_box(model):
                raise QuestionError("%s: Box needs Jev 1.14 or newer" % q["name"])
    return active


def wire(questions, presence=True):
    """The 'questions' object of a request."""
    out = {}
    for q in questions:
        item = {"type": q["type"], "instructions": q["instructions"]}
        if q["type"] == "choice":
            item["criteria"] = dict(zip(q["keys"], q["labels"]))
        elif q["type"] == "score":
            item["criteria"] = list(q["labels"])     # a list, lowest level first
        elif q["type"] == "box" and presence:
            # Box always answers with a box, also when there is nothing to find.
            out[q["name"] + PRESENCE] = {
                "type": "noul", "instructions": "Is this visible in the image: %s" % q["instructions"]}
        out[q["name"]] = item
    return out
