"""Answers to channels and table rows. No TouchDesigner here."""

from decision_questions import PRESENCE

HEADER = ["name", "type", "answer", "value", "confidence", "timestamp", "model"]
BOX = ("x0", "y0", "x1", "y1", "cx", "cy", "w", "h", "confidence")
FULL = (0.0, 0.0, 1.0, 1.0)


class AnswerError(ValueError):
    """The provider's answer does not match the question."""


def names(q):
    """Channel names of one question, in output order."""
    if q["type"] == "noul":
        fields = ["p_yes", "gate", "changed"]
    elif q["type"] == "choice":
        fields = ["index", "confidence"] + ["p_" + k for k in q["keys"]] + ["changed"]
    elif q["type"] == "score":
        fields = ["value", "level", "confidence"] + ["p_" + k for k in q["keys"]] + ["changed"]
    else:
        fields = list(BOX) + ["present", "changed"]
    return ["%s_%s" % (q["name"], f) for f in fields]


def gate(p, threshold, hysteresis, was_on):
    """Threshold with a band: on above its top, off below its bottom."""
    half = hysteresis / 2.0
    return p >= threshold - half if was_on else p >= threshold + half


def _float(value, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise AnswerError("no %s in the answer" % what)
    return float(value)


class Outputs:
    """Keeps the last values, so channels hold between requests."""

    def __init__(self):
        self.channels, self.rows, self._answered = {}, {}, set()

    def layout(self, questions):
        """Make the channels exist before the first answer; keep known values."""
        old = self.channels
        self.channels = {n: old.get(n, 0.0) for q in questions for n in names(q)}
        present = {(q["name"], q["type"], tuple(q["keys"])) for q in questions}
        self._answered &= present
        self.rows = {q["name"]: self.rows[q["name"]] for q in questions
                     if q["name"] in self.rows and (q["name"], q["type"], tuple(q["keys"])) in self._answered}

    def clear_changed(self):
        """The *_changed channels are 1 for one frame."""
        hit = [n for n, v in self.channels.items() if n.endswith("_changed") and v]
        for n in hit:
            self.channels[n] = 0.0
        return bool(hit)

    def apply(self, questions, answers, timestamp="", model="", rect=FULL):
        """Returns one event per question. Nothing changes if an answer is unusable."""
        fresh, rows, events = dict(self.channels), {}, []
        for q in questions:
            raw = answers.get(q["name"])
            if not isinstance(raw, dict):
                raise AnswerError("%s: no answer" % q["name"])
            try:
                event = getattr(self, "_" + q["type"])(q, raw, fresh, answers, rect)
            except AnswerError as exc:
                raise AnswerError("%s: %s" % (q["name"], exc))
            event.update(name=q["name"], type=q["type"], raw=raw)
            rows[q["name"]] = [q["name"], q["type"], event["answer"], "%.4f" % event["value"],
                               "%.4f" % event["confidence"], timestamp, model]
            events.append(event)
        self.channels = fresh
        self.rows.update(rows)
        self._answered |= {(q["name"], q["type"], tuple(q["keys"])) for q in questions}
        return events

    def _first(self, q):
        return (q["name"], q["type"], tuple(q["keys"])) not in self._answered

    def _set(self, q, out, **fields):
        for field, value in fields.items():
            out["%s_%s" % (q["name"], field)] = float(value)

    def _flip(self, q, out, field, value):
        """Set a value and its *_changed channel. The first answer is no change."""
        before = out.get("%s_%s" % (q["name"], field), 0.0)
        changed = before != float(value) and not self._first(q)
        self._set(q, out, **{field: value, "changed": changed})
        return changed

    def _noul(self, q, raw, out, answers, rect):
        p = _float(raw.get("noul"), "probability")
        on = gate(p, q["threshold"], q["hysteresis"], bool(out.get(q["name"] + "_gate")))
        self._set(q, out, p_yes=p)
        changed = self._flip(q, out, "gate", on)
        return {"answer": "yes" if on else "no", "value": p, "confidence": max(p, 1 - p),
                "probs": {"yes": p, "no": 1 - p}, "changed": changed, "gate": on}

    def _probabilities(self, q, raw, keys):
        found = raw.get("probabilities")
        if not isinstance(found, dict):
            raise AnswerError("no probabilities in the answer")
        probs = [float(found.get(k) or 0.0) for k in keys]
        if not any(probs):
            raise AnswerError("the probabilities do not match the options")
        return probs

    def _choice(self, q, raw, out, answers, rect):
        probs = self._probabilities(q, raw, q["keys"])
        index = q["keys"].index(raw["choice"]) if raw.get("choice") in q["keys"] else probs.index(max(probs))
        confidence = raw.get("confidence")
        confidence = float(confidence) if isinstance(confidence, (int, float)) else probs[index]
        self._set(q, out, confidence=confidence, **{"p_" + k: p for k, p in zip(q["keys"], probs)})
        changed = self._flip(q, out, "index", index)
        return {"answer": q["labels"][index], "value": index, "confidence": confidence,
                "probs": dict(zip(q["labels"], probs)), "changed": changed}

    def _score(self, q, raw, out, answers, rect):
        count = len(q["keys"])
        probs = self._probabilities(q, raw, [str(i) for i in range(count)])
        level = probs.index(max(probs))
        value = min(max(_float(raw.get("score"), "score") / (count - 1), 0.0), 1.0)
        confidence = raw.get("confidence")
        confidence = float(confidence) if isinstance(confidence, (int, float)) else probs[level]
        self._set(q, out, value=value, confidence=confidence,
                  **{"p_" + k: p for k, p in zip(q["keys"], probs)})
        changed = self._flip(q, out, "level", level)
        return {"answer": q["labels"][level], "value": value, "confidence": confidence,
                "probs": dict(zip(q["labels"], probs)), "changed": changed}

    def _box(self, q, raw, out, answers, rect):
        box = raw.get("box")
        if not isinstance(box, dict):
            raise AnswerError("no box in the answer")
        confidence = float(raw.get("confidence") or 0.0)
        hidden, present = answers.get(q["name"] + PRESENCE), True
        if isinstance(hidden, dict):
            present = gate(_float(hidden.get("noul"), "probability"), q["threshold"],
                           q["hysteresis"], bool(out.get(q["name"] + "_present")))
        # Jev counts from the top left of what was sent. TouchDesigner counts
        # from the bottom left, and the padding is not part of the picture.
        left, bottom, width, height = rect
        def inside(v, start, size):
            return min(max((v - start) / size, 0.0), 1.0)
        x0 = inside(_float(box.get("left"), "left"), left, width)
        x1 = inside(_float(box.get("right"), "right"), left, width)
        y0 = inside(1 - _float(box.get("bottom"), "bottom"), bottom, height)
        y1 = inside(1 - _float(box.get("top"), "top"), bottom, height)
        if present:
            self._set(q, out, x0=x0, y0=y0, x1=x1, y1=y1, cx=(x0 + x1) / 2, cy=(y0 + y1) / 2,
                      w=x1 - x0, h=y1 - y0, confidence=confidence)
        changed = self._flip(q, out, "present", present)
        return {"answer": "%.4f %.4f %.4f %.4f" % (x0, y0, x1, y1) if present else "not found",
                "value": float(present), "confidence": confidence, "probs": {},
                "changed": changed}
