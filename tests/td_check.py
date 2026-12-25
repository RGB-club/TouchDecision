"""Checks the built component inside TouchDesigner, against a fake Jev on this PC.

  f = r'C:/path/to/touchdecision/tests/td_check.py'
  exec(compile(open(f, encoding='utf-8').read(), f, 'exec'))

Builds TouchDecision.tox, loads it into /project1 and prints PASS or FAIL for
each check. Takes about a minute. Use an empty project.
"""

import http.server
import io
import json
import os
import struct
import threading
import time
import traceback

HERE = os.path.dirname(os.path.abspath((lambda: 0).__code__.co_filename))
ROOT = os.path.dirname(HERE)
LINES = []


def say(text):
    LINES.append(text)
    print(text)


def check(name, ok, got=""):
    say("%s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok else "   got: %r" % (got,)))


class FakeJev(http.server.BaseHTTPRequestHandler):
    """Answers every question type; noul follows the state's 'level'."""
    seen, delay, error, quota = [], 0.0, None, {}

    def do_POST(self):
        cls = FakeJev
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        cls.seen.append((body, self.headers))
        time.sleep(cls.delay)
        level = body["state"].get("values", {}).get("level", 0.9)
        answers = {}
        for name, q in body["questions"].items():
            if q["type"] == "noul":
                answers[name] = {"type": "noul", "noul": level}
            elif q["type"] == "choice":
                keys = list(q["criteria"])
                answers[name] = {"choice": keys[-1], "confidence": 0.8,
                                 "probabilities": {k: 0.8 if k == keys[-1] else 0.2 / (len(keys) - 1) for k in keys}}
            elif q["type"] == "score":
                n = len(q["criteria"])
                answers[name] = {"score": n - 1, "confidence": 1.0,
                                 "probabilities": {str(i): float(i == n - 1) for i in range(n)}}
            else:
                answers[name] = {"box": {"top": 0.4, "bottom": 0.5, "left": 0.25, "right": 0.5}, "confidence": 0.9}
        status, reply = cls.error or (200, {"model": body["model"], "answers": answers, "usage": {"input_tokens": 100}})
        raw = json.dumps(reply).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(raw)))
        for name, value in cls.quota.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *args):
        pass


def jpeg_size(raw):
    """(width, height) from a JPEG's frame header."""
    f = io.BytesIO(raw)
    f.read(2)
    while True:
        marker, length = struct.unpack(">HH", f.read(4))
        if 0xFFC0 <= marker <= 0xFFC3:
            _, h, w = struct.unpack(">BHH", f.read(5))
            return w, h
        f.seek(length - 2, 1)


def ds_size(comp):
    """What the next picture would be sent at."""
    ext = comp.ext.TouchDecisionExt
    kind, raw, rect = ext.capture()
    fit = comp.op("fit_image")
    return fit.width, fit.height, rect


def checks():
    """Each yield waits that many frames."""
    import base64
    os.environ["TOUCHDECISION_NO_BUILD"] = "1"
    path = os.path.join(ROOT, "build_touchdecision.py")
    scope = {**globals(), "__name__": "build"}
    with open(path, encoding="utf-8") as f:
        exec(compile(f.read(), path, "exec"), scope)
    scope["build_touchdecision"]().destroy()
    yield 2
    home = op("/project1")
    comp = home.loadTox(os.path.join(ROOT, "TouchDecision.tox"))
    yield 5
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeJev)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    seen, par = FakeJev.seen, comp.par
    chan = lambda name: float(comp.op("out_channels")[name]) if comp.op("out_channels")[name] is not None else None

    def wait(requests=None, frames=600):
        """Until that many requests came in and the answer is out."""
        for _ in range(frames):
            if (requests is None or len(seen) >= requests) and not comp.ext.TouchDecisionExt.worker.busy:
                break
            yield 1
        yield 2

    # As shipped
    check("ships switched off, without a key", not par.Active and par.Apikey == "", (par.Active, par.Apikey))
    check("pages", [p.name for p in comp.customPages] ==
          ["Decide", "Questions", "State", "Provider", "Danger Zone", "Debug"], [p.name for p in comp.customPages])
    check("sequence parameters", par.Q0name == "question" and par.Q0threshold == 0.5 and par.Q0active == True,
          [p.name for p in comp.customPars if p.name.startswith("Q")])
    check("no errors", not comp.errors(recurse=True), comp.errors(recurse=True))
    about = comp.op("about").text if comp.op("about") else ""
    missing = [n for n in ("Enableimages", "Statedat", "Statechop", "Imagetop", "Context", "Keysource", "Keyenv", "Keyfile",
                           "Apikey", "Provider", "Active", "Mode", "Decide", "Status", "Questionsdat", "Logrequests",
                           "Createcallbacks", "Q0name", "Q0type", "Q0instructions", "Q0options", "Q0threshold",
                           "Q0hysteresis", "Q0active") if n not in about or getattr(par, n, None) is None]
    check("about names real parameters", about and not missing, missing)
    check("inputs and outputs", (len(comp.inputConnectors), len(comp.outputConnectors)) == (3, 3))
    check("meta channels", chan("busy") == 0 and chan("quota") == 1, comp.Channels())

    par.Provider = "custom"
    yield 2
    check("provider sets the key variable", par.Keyenv == "TOUCHDECISION_KEY", par.Keyenv.eval())
    par.Baseurl, par.Keysource, par.Apikey = "http://127.0.0.1:%d" % server.server_port, "par", "test-key"
    par.Q0name, par.Q0instructions = "loud", "Is it loud?"
    text, level, picture = home.create(textDAT, "t"), home.create(constantCHOP, "c"), home.create(rampTOP, "p")
    text.text, level.par.const0name, level.par.const0value = "Grüße aus Wien", "level", 0.9
    comp.inputConnectors[0].connect(text)
    comp.inputConnectors[1].connect(level)
    yield 3
    check("channels exist before the first answer", chan("loud_p_yes") == 0 and chan("loud_gate") == 0, comp.Channels())
    par.Decide.pulse()
    yield 30
    check("off means off", not seen and "Active is off" in par.Status.eval(), par.Status.eval())

    # A first decision, with callbacks
    par.Createcallbacks.pulse()
    yield 2
    calls = home.op("touchDecision_callbacks")
    check("callbacks DAT", calls is not None and par.Callbacks.eval() == calls)
    calls.text = ("def onDecision(comp, *a):\n    comp.store('decided', a[:3])\n"
                  "def onGateChange(comp, *a):\n    comp.store('gate', a)\n"
                  "def onError(comp, *a):\n    comp.store('failed', a)\n")
    par.Active = True
    yield 2
    par.Decide.pulse()
    yield from wait(1)
    body, headers = seen[0] if seen else ({}, {})
    check("request", body == {"model": "jev-1.16.0", "state": {"text": "Grüße aus Wien", "values": {"level": 0.9}},
                              "questions": {"loud": {"type": "noul", "instructions": "Is it loud?"}}}, body)
    check("key", headers.get("Authorization") == "Bearer test-key")
    check("channels", abs(chan("loud_p_yes") - 0.9) < 1e-5 and chan("loud_gate") == 1 and chan("requests") == 1
          and chan("busy") == 0 and chan("cost") > 0, comp.Channels())
    check("answers table", [c.val for c in comp.op("out_answers").row(1)][:4] == ["loud", "noul", "yes", "0.9000"])
    check("onDecision", comp.fetch("decided", None) == ("loud", "noul", "yes"), comp.fetch("decided", None))
    check("status", par.Status == "OK", par.Status.eval())
    yield 40
    par.Decide.pulse()
    yield 60
    check("cache", len(seen) == 1, len(seen))

    # On change, and the one-frame pulse
    par.Mode = "change"
    yield from wait()
    yield 60
    count, pulses = len(seen), 0
    level.par.const0value = 0.1
    for _ in range(90):
        pulses += chan("loud_changed")
        yield 1
    check("on change asks once", len(seen) == count + 1, len(seen) - count)
    check("gate closes", chan("loud_gate") == 0 and comp.fetch("gate", None) == ("loud", False), comp.fetch("gate", None))
    check("changed lasts one frame", pulses == 1, pulses)
    level.par.const0value = 0.101
    yield 60
    check("below the change threshold", len(seen) == count + 1, len(seen) - count)

    # A slow answer does not hold up the frames
    FakeJev.delay = 1.5
    level.par.const0value = 0.7
    gaps, last, held = [], time.perf_counter(), False
    for _ in range(100):
        yield 1
        now = time.perf_counter()
        gaps.append(now - last)
        last = now
        held = held or chan("busy") == 1
    check("frames go on during a request", held and max(gaps) < 0.25, max(gaps))
    yield from wait()
    level.par.const0value = 0.3
    yield 45
    par.Active = False
    before = chan("loud_p_yes")
    yield 150
    check("switching off drops the answer", chan("loud_p_yes") == before and chan("busy") == 0, chan("loud_p_yes"))
    FakeJev.delay = 0.0

    # Choice, score, box
    par.Mode, par.Active = "pulse", True
    comp.seq.Q.numBlocks = 4
    par.Q1name, par.Q1type, par.Q1instructions, par.Q1options = "scene", "choice", "Which?", "empty, small group"
    par.Q2name, par.Q2type, par.Q2instructions, par.Q2options = "mood", "score", "How lively?", "low, mid, high"
    par.Q3name, par.Q3type, par.Q3instructions = "ball", "box", "The ball"
    yield 3
    check("box needs images", "Enable Images" in par.Status.eval(), par.Status.eval())
    picture.par.outputresolution, picture.par.resolutionw, picture.par.resolutionh = "custom", 1000, 100
    comp.inputConnectors[2].connect(picture)
    par.Enableimages, level.par.const0value = True, 0.9
    yield 3
    count = len(seen)
    par.Decide.pulse()
    yield from wait(count + 1)
    body, headers = seen[-1]
    assets = list(body.get("assets", {}).items())
    check("image is sent and named in the state", len(assets) == 1 and body["state"].get("image") == assets[0][0]
          and headers.get("TypeSafe-Danger-Zone-Images") == "true", list(body))
    size = jpeg_size(base64.b64decode(assets[0][1]["data_base64"])) if assets else None
    check("image is resized and padded", size == (512, 280), size)
    check("criteria", body["questions"]["scene"]["criteria"] == {"empty": "empty", "small_group": "small group"}
          and body["questions"]["mood"]["criteria"] == ["low", "mid", "high"])
    check("choice", chan("scene_index") == 1 and abs(chan("scene_p_small_group") - 0.8) < 1e-5, comp.Channels())
    check("score", chan("mood_value") == 1 and chan("mood_level") == 2, comp.Channels())
    check("box", chan("ball_present") == 1 and abs(chan("ball_x0") - 0.25) < 1e-5
          and 0.5 <= chan("ball_y0") < chan("ball_y1") <= 1, [chan("ball_" + c) for c in ("x0", "y0", "x1", "y1")])
    par.Provider, par.Baseurl = "chopchat", ""
    picture.par.resolutionw, picture.par.resolutionh = 2000, 1000
    par.Imagesize = 1568
    yield 2
    width, height, _ = ds_size(comp)
    check("ChopChat pictures stop at 1024 px", (width, height) == (1024, 512), (width, height))
    par.Provider, par.Baseurl, par.Keysource, par.Apikey = "custom", "http://127.0.0.1:%d" % server.server_port, "par", "test-key"
    par.Imagesize = 512
    picture.par.resolutionw, picture.par.resolutionh = 1000, 100
    yield 2
    par.Imageformat = "png"
    yield 35
    count = len(seen)
    par.Decide.pulse()
    yield from wait(count + 1)
    asset = list(seen[-1][0]["assets"].values())[0]
    check("png", asset["format"] == "png" and base64.b64decode(asset["data_base64"])[:4] == b"\x89PNG")

    # Questions from a table
    table = home.create(tableDAT, "q")
    table.clear()
    table.appendRow(["name", "type", "instructions"])
    table.appendRow(["dark", "noul", "Is it dark?"])
    par.Enableimages, par.Questionsdat = False, table
    yield 3
    check("questions table", chan("dark_gate") == 0 and chan("loud_gate") is None, comp.Channels())
    table.appendRow(["dark", "noul", "Twice"])
    yield 3
    check("table edits are checked", "two questions" in par.Status.eval(), par.Status.eval())
    table.deleteRow(2)
    yield 3

    # Errors
    par.Cache, par.Logrequests, par.Mode, par.Mininterval = False, True, "continuous", 0.1
    yield from wait(len(seen) + 2)
    FakeJev.error = (401, {"detail": "Invalid API key"})
    for _ in range(120):
        yield 1
        if chan("error"):
            break
    value, count = chan("dark_p_yes"), len(seen)
    yield 90
    check("a refused key stops the requests", len(seen) == count and chan("error") == 1, len(seen) - count)
    check("the last answer stays", value > 0 and chan("dark_p_yes") == value, value)
    check("onError", comp.fetch("failed", None) == ("auth", "Invalid API key"), comp.fetch("failed", None))
    check("the COMP shows the error", "Invalid API key" in comp.scriptErrors(), comp.scriptErrors())
    FakeJev.error = None
    par.Apikey = "new-key"
    yield from wait(count + 1)
    check("a new key goes on", chan("error") == 0 and not comp.scriptErrors(), (par.Status.eval(), comp.scriptErrors()))
    log = comp.op("out_log")
    check("log", log.numRows > 3 and "key" not in " ".join(c.val for c in log.col(2) if "Invalid" not in c.val), log.numRows)
    par.Mode = "pulse"
    yield from wait()
    par.Testconnection.pulse()
    yield 30
    check("test connection", par.Status.eval().startswith("Connected: jev-1.16.0"), par.Status.eval())

    # The last free decision of the day
    FakeJev.quota = {"X-Decide-Limit": "250", "X-Decide-Remaining": "0", "X-Decide-Reset": "2"}
    count = len(seen)
    par.Decide.pulse()
    yield from wait(count + 1)
    shown = comp.scriptErrors()
    check("a used up allowance shows a warning, not an error", "Warning" in shown and "used up" in shown
          and "Error" not in shown and chan("error") == 0 and chan("quota") == 0, (shown, comp.Channels()))
    FakeJev.quota = {}
    par.Decide.pulse()
    yield 45
    check("nothing is asked until the reset", len(seen) == count + 1 and comp.scriptErrors(), len(seen) - count)
    yield from wait(count + 2)
    check("the pulse is answered after the reset", len(seen) == count + 2 and not comp.scriptErrors(), len(seen) - count)
    FakeJev.quota = {"X-Decide-Limit": "250", "X-Decide-Remaining": "0", "X-Decide-Reset": "1"}
    par.Decide.pulse()
    yield from wait(count + 3)
    warned = "used up" in comp.scriptErrors()
    yield 90
    check("the reset alone removes the warning", warned and not comp.scriptErrors() and chan("quota") == 1
          and par.Status == "Ready", (warned, comp.scriptErrors(), par.Status.eval()))
    FakeJev.quota = {}
    par.Keysource, par.Keyenv = "env", "NOT_SET_ANYWHERE"
    yield 2
    par.Decide.pulse()
    yield 30
    check("missing key", "environment variable NOT_SET_ANYWHERE" in par.Status.eval(), par.Status.eval())
    par.Mode = "interval"
    twin = home.copy(comp, name="third")        # starts like a project that is opened
    yield 40
    check("a missing key still shows after loading", "NOT_SET_ANYWHERE" in twin.par.Status.eval() and twin.scriptErrors(),
          twin.par.Status.eval())
    twin.destroy()
    par.Mode = "pulse"
    par.Provider = "openrouter"
    yield 2
    check("models per provider", par.Model == "typesafe/jev-1.14", par.Model.eval())
    copy = home.copy(comp, name="second")
    yield 3
    check("the node shows its channels", comp.viewer and comp.par.opviewer.eval() == comp.op("out_channels"), comp.par.opviewer.eval())
    check("a copy works on its own", copy.ext.TouchDecisionExt.worker is not comp.ext.TouchDecisionExt.worker and not copy.errors(recurse=True), copy.errors(recurse=True))
    copy.destroy()
    server.shutdown()


def finish():
    failed = sum(line.startswith("FAIL") for line in LINES)
    say("%d checks, %d failed" % (sum(line[:4] in ("PASS", "FAIL") for line in LINES), failed))
    if os.environ.get("TD_OUT"):
        with open(os.environ["TD_OUT"], "w", encoding="utf-8") as f:
            f.write("\n".join(LINES))
        project.quit(force=True)


def step(steps):
    try:
        frames = next(steps)
    except StopIteration:
        return finish()
    except Exception:
        say("FAIL  " + traceback.format_exc())
        return finish()
    run("args[0](args[1])", step, steps, delayFrames=frames)


step(checks())
