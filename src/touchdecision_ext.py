"""The TouchDecision COMP: reads parameters and inputs, triggers requests,
writes outputs. The only module that touches TouchDesigner, main thread only.
"""

import base64
import collections
import json
import time
import uuid
import webbrowser

import decision_client as client
import decision_questions as dq
import decision_state as ds
from decision_outputs import HEADER, AnswerError, Outputs
from decision_worker import Worker

KEY_PAGE = "https://chopchat.io/dashboard/ide"
META = ("busy", "stale", "latency", "cost", "cost_total", "quota", "error", "requests")
FIELDS = ("name", "type", "instructions", "options", "threshold", "hysteresis", "active")
CACHE_SIZE = 128


class TouchDecisionExt:
    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.Revision = tdu.Dependency(0)       # script_channels cooks when this moves
        self.outputs = Outputs()
        self.worker = Worker()
        self.cache = collections.OrderedDict()
        self.meta = dict.fromkeys(META, 0.0)
        self.meta["quota"] = 1.0
        self.settling = 10                      # frames until edits send events, nothing is asked before
        self.job = None                         # what the running request is about
        self.want = False                       # a pulse is waiting for its turn
        self.sent_at = self.answered_at = None
        self.last_look = None                   # the state of the last request
        self.next_look = 0.0                    # when On Change compares again
        self.blocked_until, self.failures, self.auth_failed = 0.0, 0, False
        self.quota_reset = None                 # when a used up allowance starts again
        ownerComp.clearScriptErrors(recurse=False)
        self.refresh_provider()
        self.refresh_questions()

    def onDestroyTD(self):
        self.worker.drop()

    # ---- For scripts ------------------------------------------------------

    def Decide(self):
        """Ask now, or as soon as the minimum interval allows."""
        self.settling = 0
        if not self.ownerComp.par.Active:
            self.status("Active is off, nothing was sent")
            return
        self.want, self.auth_failed = True, False

    def Channels(self):
        """Every output channel as a dict."""
        return {**self.outputs.channels, **self.meta}

    # ---- Events -----------------------------------------------------------

    def OnValueChange(self, par):
        name = par.name
        if name in ("Status", "Version"):
            return
        self.blocked_until, self.failures, self.auth_failed = 0.0, 0, False
        self.quota_reset = None
        self.meta["error"] = 0.0                # the edit may be the fix
        self.ownerComp.clearScriptErrors(recurse=False)
        if name == "Provider":
            self.refresh_provider(changed=True)
        if name == "Active" and not par.eval():
            self.worker.drop()
            self.job, self.want = None, False
            self.meta["busy"] = 0.0
        if name in ("Baseurl", "Context"):
            self.last_look = None
        if name == "Loglength":
            self.trim_log()
        if name.startswith("Q") or name in ("Provider", "Model", "Enableimages", "Active"):
            self.refresh_questions()
        self.publish()

    def OnPulse(self, par):
        action = {"Decide": self.Decide, "Testconnection": self.test, "Clearcache": self.cache.clear,
                  "Createcallbacks": self.create_callbacks,
                  "Getkey": lambda: webbrowser.open(KEY_PAGE)}.get(par.name)
        if action is not None:
            action()

    def OnQuestionsTable(self):
        self.refresh_questions()

    def Tick(self):
        """Once per frame."""
        now = time.monotonic()
        if self.settling:                       # a script may edit right after loading
            self.settling -= 1
            if not self.settling:
                self.refresh_questions()
        dirty = self.outputs.clear_changed()
        outcome = self.worker.poll()
        if outcome is None and self.worker.busy and now - self.sent_at > self.job["timeout"] + 5:
            self.worker.drop()
            outcome = None, client.DecisionError("timeout", "no answer")
        if outcome is not None:
            self.finish(*outcome)
            dirty = True
        if self.answered_at is not None:
            stale = float(int(now - self.answered_at))      # whole seconds: one cook each
            if stale != self.meta["stale"]:
                self.meta["stale"] = stale
                dirty = True
        if self.quota_reset is not None and now >= self.quota_reset:
            self.quota_reset, self.meta["quota"] = None, 1.0
            self.ownerComp.clearScriptErrors(recurse=False)
            self.status("Ready")
            dirty = True
        if self.due(now):
            self.want = False
            self.send()
            dirty = True
        if dirty:
            self.publish()

    # ---- Trigger ----------------------------------------------------------

    def due(self, now):
        par = self.ownerComp.par
        if self.settling or self.worker.busy or self.auth_failed or now < self.blocked_until or not par.Active:
            return False
        floor = par.Mininterval.eval()
        since = now - self.sent_at if self.sent_at is not None else float("inf")
        if since < floor:
            return False
        mode = par.Mode.eval()
        if self.want or mode == "continuous":
            return True
        if mode == "interval":
            return since >= par.Interval.eval()
        if mode == "change" and now >= self.next_look:
            self.next_look = now + floor
            return self.state_changed()
        return False

    def state_changed(self):
        if self.last_look is None:
            return True
        par = self.ownerComp.par
        text, values, picture = self.look()
        old_text, old_values, old_picture = self.last_look
        if text != old_text or ds.values_changed(old_values, values, par.Changethreshold.eval()):
            return True
        if picture is None or old_picture is None:
            return picture is not old_picture
        return float(abs(picture - old_picture).mean()) >= par.Imagechange.eval()

    # ---- State ------------------------------------------------------------

    def source(self, index, inside, par):
        """The wired input, else the operator in the parameter."""
        connectors = self.ownerComp.inputConnectors
        if index < len(connectors) and connectors[index].connections:
            return self.ownerComp.op(inside)
        return par.eval()

    def image_top(self):
        par = self.ownerComp.par
        return self.source(2, "in_image", par.Imagetop) if par.Enableimages else None

    def look(self):
        """(text, values, small grey picture) as they are now."""
        par = self.ownerComp.par
        dat, chop = self.source(0, "in_state", par.Statedat), self.source(1, "in_values", par.Statechop)
        text, values, picture = None, {}, None
        if dat is not None:
            text = ds.table_state([[c.val for c in row] for row in dat.rows()]) if dat.isTable else dat.text
        if chop is not None and chop.numSamples:
            values = ds.rounded({c.name: c[0] for c in chop.chans()}, par.Chopprecision.eval())
        if self.image_top() is not None:
            small = self.ownerComp.op("small_image")
            small.cook(force=True)
            picture = small.numpyArray()[:, :, :3].mean(axis=2)
        return text, values, picture

    def capture(self):
        """(format, bytes, rect) of the image to send."""
        par, top, fit = self.ownerComp.par, self.image_top(), self.ownerComp.op("fit_image")
        top.cook()
        longest = par.Imagesize.eval()
        longest = min(longest, client.PROVIDERS[par.Provider.eval()].get("max_side") or longest)
        width, height, rect = ds.image_size(top.width, top.height, longest)
        fit.par.resolutionw, fit.par.resolutionh = width, height
        fit.cook(force=True)
        if (fit.width, fit.height) != (width, height):
            raise dq.QuestionError("the image could not be resized to %d x %d" % (width, height))
        if par.Imageformat.eval() == "png":
            return "png", bytes(fit.saveByteArray(".png")), rect
        return "jpg", bytes(fit.saveByteArray(".jpg", quality=par.Jpegquality.eval() / 100.0)), rect

    # ---- Questions --------------------------------------------------------

    def read_questions(self):
        par = self.ownerComp.par
        table = par.Questionsdat.eval()
        if table is not None:
            questions = dq.from_rows([[c.val for c in row] for row in table.rows()])
        else:
            blocks = [{f: par["Q%d%s" % (i, f)].eval() for f in FIELDS}
                      for i in range(self.ownerComp.seq.Q.numBlocks)]
            questions = [dq.question(**block) for block in blocks if block["active"]]
        return dq.validate(questions, bool(par.Enableimages), par.Model.eval())

    def refresh_questions(self):
        """After an edit: check the questions and lay out their channels."""
        self.last_look = None
        try:
            self.outputs.layout(self.read_questions())
            text = "Ready" if self.ownerComp.par.Active else "Off"
        except dq.QuestionError as exc:
            text = str(exc)
        self.status(text)
        self.write_answers()
        self.publish()

    # ---- Request ----------------------------------------------------------

    def send(self):
        par = self.ownerComp.par
        self.sent_at = time.monotonic()
        try:
            questions = self.read_questions()
            self.outputs.layout(questions)
            model = client.check_model(par.Model.eval())
            wire = dq.wire(questions, bool(par.Boxautopresence))
            look = self.look()
            text, values, _ = look
            kind, image, rect, name = "", b"", (0.0, 0.0, 1.0, 1.0), None
            if self.image_top() is not None:
                kind, image, rect = self.capture()
                name = uuid.uuid4().hex         # Jev finds the image by this text
            elif any(q["type"] == "box" for q in questions):
                raise dq.QuestionError("Box needs an image: wire a TOP or set Image TOP")
            context = par.Context.eval()
            state = ds.build(context, text, values, name)
            if not state:
                raise dq.QuestionError("there is no state: wire an input or fill in the State page")
            self.last_look = look
            mark = ds.fingerprint(par.Provider.eval(), par.Baseurl.eval(), model, wire,
                                  ds.build(context, text, values), image, list(rect))
            job = {"kind": "decide", "questions": questions, "rect": rect, "mark": mark}
            if par.Cache and mark in self.cache:
                self.cache.move_to_end(mark)
                self.deliver(job, dict(self.cache[mark], latency=0.0, cost=0.0, quota=None))
                return
            body = {"model": model, "state": state, "questions": wire}
            if name:
                body["assets"] = {name: {"type": "image", "format": kind,
                                         "data_base64": base64.b64encode(image).decode("ascii")}}
            self.start(job, body)
        except dq.QuestionError as exc:
            self.fail("validation", str(exc))
        except client.DecisionError as exc:
            self.fail(exc.code, exc.message)

    def start(self, job, body):
        """Hands plain data to the thread, never an operator."""
        par = self.ownerComp.par
        provider, timeout = par.Provider.eval(), par.Timeout.eval()
        url = client.endpoint(provider, par.Baseurl.eval())
        key = client.resolve_key(par.Keysource.eval(), par.Keyenv.eval(), par.Keyfile.eval(), par.Apikey.eval())
        self.log("request", client.loggable(body))
        self.job, self.sent_at = dict(job, timeout=timeout), time.monotonic()
        self.worker.start(lambda: client.decide(provider, url, key, body, timeout))
        self.meta["busy"] = 1.0

    def test(self):
        self.settling = 0
        if self.worker.busy:
            self.status("A request is running, try again in a moment")
            return
        try:
            body = {"model": client.check_model(self.ownerComp.par.Model.eval()),
                    "state": {"text": "The light is on."},
                    "questions": {"test": {"type": "noul", "instructions": "Is the light on?"}}}
            self.start({"kind": "test"}, body)
            self.status("Testing ...")
        except client.DecisionError as exc:
            self.fail(exc.code, exc.message)
        self.publish()

    def finish(self, result, error):
        job, self.job = self.job, None
        self.meta["busy"] = 0.0
        if error is not None:
            if not isinstance(error, client.DecisionError):
                error = client.DecisionError("provider", "%s: %s" % (type(error).__name__, error))
            self.log("error", "%s: %s" % (error.code, error.message))
            self.fail(error.code, error.message, error.retry_after)
            return
        self.log("response", json.dumps(result["raw"], ensure_ascii=False))
        self.meta["requests"] += 1
        self.meta["cost_total"] += result["cost"]
        if job["kind"] == "test":
            self.succeed(result)
            self.status("Connected: %s answered in %.1f s" % (result["model"], result["latency"]))
        elif self.deliver(job, result) and self.ownerComp.par.Cache:
            self.cache[job["mark"]] = result
            while len(self.cache) > CACHE_SIZE:
                self.cache.popitem(last=False)

    def deliver(self, job, result):
        try:
            events = self.outputs.apply(job["questions"], result["answers"],
                                        time.strftime("%Y-%m-%d %H:%M:%S"), result["model"], job["rect"])
        except AnswerError as exc:
            self.fail("provider", str(exc))
            return False
        self.succeed(result)
        self.answered_at, self.meta["stale"] = time.monotonic(), 0.0
        self.write_answers()
        self.publish()
        for e in events:
            self.callback("onDecision", e["name"], e["type"], e["answer"], e["probs"], e["raw"])
            if "gate" in e and e["changed"]:
                self.callback("onGateChange", e["name"], e["gate"])
        return True

    def succeed(self, result):
        self.failures, self.auth_failed, self.blocked_until = 0, False, 0.0
        self.quota_reset = None
        self.meta.update(error=0.0, latency=result["latency"], cost=result["cost"])
        self.ownerComp.clearScriptErrors(recurse=False)
        self.status("OK")
        if result["quota"]:
            left, reset = result["quota"]
            self.meta["quota"] = left
            if left <= 0:
                self.blocked_until = self.quota_reset = time.monotonic() + (reset or 60.0)
                self.status("OK. Today's free decisions are used up")
                self.warn("Today's free decisions are used up, the outputs keep the last answer until the reset")

    def fail(self, code, message, retry_after=None):
        """Errors never clear the last good answer."""
        self.meta["error"] = 1.0
        self.quota_reset = None
        if code == "auth":
            self.auth_failed = True             # until a parameter changes or a pulse
        elif code != "timeout":
            self.failures = min(self.failures + 1, 6)
            self.blocked_until = time.monotonic() + max(min(2.0 ** self.failures, 60.0), retry_after or 0.0)
        self.status("%s: %s" % (code, message))
        self.ownerComp.clearScriptErrors(recurse=False)
        self.ownerComp.addScriptError("TouchDecision %s: %s" % (code, message))
        self.callback("onError", code, message)

    def warn(self, text):
        """A warning on the node. clearScriptErrors removes it too."""
        if hasattr(self.ownerComp, "addScriptWarning"):     # older builds only have errors
            self.ownerComp.addScriptWarning("TouchDecision: " + text)

    # ---- Writing ----------------------------------------------------------

    def publish(self):
        self.Revision.val += 1

    def status(self, text):
        if self.ownerComp.par.Status.eval() != text:
            self.ownerComp.par.Status = text

    def write_answers(self):
        table = self.ownerComp.op("table_answers")
        table.clear()
        table.appendRow(HEADER)
        for row in self.outputs.rows.values():
            table.appendRow(row)

    def log(self, kind, text):
        if self.ownerComp.par.Logrequests:
            self.ownerComp.op("table_log").appendRow([time.strftime("%Y-%m-%d %H:%M:%S"), kind, text])
            self.trim_log()

    def trim_log(self):
        table, keep = self.ownerComp.op("table_log"), self.ownerComp.par.Loglength.eval()
        while table.numRows > keep + 1:
            table.deleteRow(1)

    def callback(self, name, *args):
        dat = self.ownerComp.par.Callbacks.eval()
        if dat is None:
            return
        try:
            function = getattr(dat.module, name, None)
            if function is not None:
                function(self.ownerComp, *args)
        except Exception as exc:
            print("[TouchDecision] %s in %s failed: %s: %s" % (name, dat.path, type(exc).__name__, exc))

    def create_callbacks(self):
        comp = self.ownerComp
        if comp.par.Callbacks.eval() is None:
            dat = comp.parent().copy(comp.op("callbacks_template"), name=comp.name + "_callbacks")
            dat.nodeX, dat.nodeY, dat.viewer = comp.nodeX, comp.nodeY - 150, True
            comp.par.Callbacks = dat

    # ---- Provider ---------------------------------------------------------

    def refresh_provider(self, changed=False):
        par = self.ownerComp.par
        preset = client.PROVIDERS[par.Provider.eval()]
        par.Model.menuNames = par.Model.menuLabels = preset["models"]
        if changed:
            self.meta["quota"] = 1.0
            if par.Model.eval() not in preset["models"]:
                par.Model = preset["models"][0]
            if par.Keyenv.eval() in [p["env"] for p in client.PROVIDERS.values()]:
                par.Keyenv = preset["env"]
