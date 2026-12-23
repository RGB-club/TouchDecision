"""Builds TouchDecision.tox. Run it in TouchDesigner's Textport:

  f = r'C:/path/to/touchdecision/build_touchdecision.py'
  exec(compile(open(f, encoding='utf-8').read(), f, 'exec'))

The sources are in src/. Nothing in the .tox is edited by hand.
"""

import hashlib
import json
import os

ROOT = os.path.dirname(os.path.abspath((lambda: 0).__code__.co_filename))
MODULES = ("decision_version", "decision_questions", "decision_state", "decision_client",
           "decision_worker", "decision_outputs", "touchdecision_ext")


def source_hash():
    """Of everything that goes into the .tox, independent of line endings."""
    digest = hashlib.sha256()
    names = sorted(n for n in os.listdir(os.path.join(ROOT, "src")) if n.endswith((".py", ".md")))
    for path in [os.path.join(ROOT, "build_touchdecision.py")] + [os.path.join(ROOT, "src", n) for n in names]:
        with open(path, "rb") as f:
            digest.update(f.read().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def write_manifest(path, version, comp):
    """What the release workflow checks, as it cannot open a .tox."""
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    with open(path + ".json", "w", encoding="utf-8", newline="\n") as f:
        json.dump({"version": version, "sha256": sha, "sources": source_hash(),
                   "touchdesigner": "%s.%s" % (app.version, app.build), "active": bool(comp.par.Active),
                   "apikey": bool(comp.par.Apikey.eval())}, f, indent=2)
        f.write("\n")


def build_touchdecision(parent_path="/project1", export=True):
    def read(name):
        with open(os.path.join(ROOT, "src", name), encoding="utf-8") as f:
            return f.read()

    scope = {}
    exec(read("decision_version.py"), scope)
    exec(read("decision_client.py"), scope)
    version, providers = scope["VERSION"], scope["PROVIDERS"]

    where = op(parent_path)
    if where.op("touchDecision") is not None:
        where.op("touchDecision").destroy()
    comp = where.create(baseCOMP, "touchDecision")
    comp.nodeX, comp.nodeY = 0, 0

    # ---- Parameters -------------------------------------------------------
    def add(page, style, name, label, default=None, help="", **attrs):
        par = getattr(page, "append" + style)(name, label=label)[0]
        for key, value in attrs.items():
            setattr(par, key, value)
        if default is not None:
            par.default = default
            par.val = default
        par.help = help
        return par

    def menu(page, name, label, items, default, help="", style="Menu", **attrs):
        return add(page, style, name, label, default, help, menuNames=[i[0] for i in items],
                   menuLabels=[i[1] for i in items], **attrs)

    def limits(low, high=None, slider=None):
        out = {"min": low, "clampMin": True, "normMin": low, "normMax": slider or high}
        if high is not None:
            out.update(max=high, clampMax=True)
        return out

    # First, while the names are free: blockSize turns Name into Q0name, Q1name ...
    p = comp.appendCustomPage("Questions")
    p.appendSequence("Q", label="Question")
    add(p, "Str", "Name", "Name", "question", "Start of the channel names.")
    menu(p, "Type", "Type", [("noul", "Yes / No (Noul)"), ("choice", "Choice"), ("score", "Score"),
                             ("box", "Box")], "noul", "Box finds something in the image.")
    add(p, "Str", "Instructions", "Question", "", "The question in plain words. For Box: what to find.")
    add(p, "Str", "Options", "Options", "", "Separated by commas. Choice: the options. Score: the levels, lowest first.")
    add(p, "Float", "Threshold", "Threshold", 0.5, "The gate opens above this probability.", **limits(0, 1))
    add(p, "Float", "Hysteresis", "Hysteresis", 0.05, "Width of the band around the threshold.", **limits(0, 1))
    add(p, "Toggle", "Active", "Active", True, "Off: skip this question.")
    comp.seq.Q.blockSize = 7
    comp.seq.Q.numBlocks = 1
    add(p, "DAT", "Questionsdat", "Questions DAT", startSection=True,
        help="Optional table with a header row: name, type, instructions, options, threshold, hysteresis, "
             "active. Replaces the questions above.")

    p = comp.appendCustomPage("Decide")
    add(p, "Toggle", "Active", "Active", False, "Off: nothing is sent. The component ships switched off.")
    add(p, "Pulse", "Decide", "Decide", help="Ask now.")
    add(p, "Str", "Status", "Status", "Off", "What happened last.", readOnly=True)
    menu(p, "Mode", "Mode", [("pulse", "Pulse"), ("change", "On Change"), ("interval", "Interval"),
                             ("continuous", "Continuous")], "pulse",
         "Pulse: only when asked. On Change: when the state changes. Interval: every few seconds. "
         "Continuous: again as soon as the answer is there.", startSection=True)
    add(p, "Float", "Interval", "Interval", 5.0, "Seconds between requests in Interval mode.",
        enableExpr="me.par.Mode == 'interval'", **limits(0.1, slider=60))
    add(p, "Float", "Mininterval", "Minimum Interval", 0.5,
        "Never ask more often than this, in seconds.",
        **limits(0.1, slider=10))
    add(p, "Float", "Changethreshold", "Change Threshold", 0.01, "On Change: how far a channel has to move.",
        enableExpr="me.par.Mode == 'change'", **limits(0, slider=1))
    add(p, "Float", "Imagechange", "Image Change", 0.03,
        "On Change: average brightness difference (0 to 1) that counts as a new image.",
        enableExpr="me.par.Mode == 'change' and me.par.Enableimages", **limits(0, 1))
    add(p, "DAT", "Callbacks", "Callbacks DAT", startSection=True,
        help="Python functions called for every answer and error.")
    add(p, "Pulse", "Createcallbacks", "Create Callbacks DAT", enableExpr="not me.par.Callbacks")

    p = comp.appendCustomPage("Provider")
    menu(p, "Provider", "Provider", [(k, v["label"]) for k, v in providers.items()], "chopchat",
         "Who answers. ChopChat: free daily allowance with the key from your chopchat.io dashboard. "
         "TypeSafe, OpenRouter: your own account. Custom: any address that speaks the same API.")
    menu(p, "Model", "Model", [(m, m) for m in providers["chopchat"]["models"]], "jev-1.16.0",
         "A fixed Jev version, so answers do not change under a running show. Box needs 1.14 or newer.",
         style="StrMenu")
    add(p, "Str", "Baseurl", "Base URL", "", "Custom only, for example http://localhost:8001",
        enableExpr="me.par.Provider == 'custom'")
    menu(p, "Keysource", "Key Source", [("env", "Environment Variable"), ("file", "Key File"),
                                        ("par", "Parameter")], "env",
         "Where the API key is. The first two never end up in your project file.", startSection=True)
    add(p, "Str", "Keyenv", "Key Variable", providers["chopchat"]["env"],
        "Name of the environment variable. Restart TouchDesigner after setting it.",
        enableExpr="me.par.Keysource == 'env'")
    add(p, "File", "Keyfile", "Key File", "", "Text file with the key in its first line. Keep it outside the project.",
        enableExpr="me.par.Keysource == 'file'")
    add(p, "Str", "Apikey", "API Key", "", "Saved in your .toe file: do not share a project with a key in here.",
        enableExpr="me.par.Keysource == 'par'", password=True)
    add(p, "Pulse", "Testconnection", "Test Connection", help="Sends one tiny question.", startSection=True)
    add(p, "Pulse", "Getkey", "Get a ChopChat Key", help="Opens your chopchat.io dashboard in the browser.",
        enableExpr="me.par.Provider == 'chopchat'")

    p = comp.appendCustomPage("State")
    add(p, "Str", "Context", "Context", "", "Fixed text that explains the situation, sent with every request.")
    add(p, "DAT", "Statedat", "State DAT", help="Text or a table. Input 1 wins when it is wired.")
    add(p, "CHOP", "Statechop", "State CHOP", help="Channels by name. Input 2 wins when it is wired.")
    add(p, "Int", "Chopprecision", "Decimal Places", 3, "For the channel values.", **limits(0, 8))

    p = comp.appendCustomPage("Danger Zone")
    add(p, "Toggle", "Enableimages", "Enable Images", False,
        "Sends a picture to the provider with every request. Image input is experimental at TypeSafe: "
        "its answers and limits can change.")
    on = "me.par.Enableimages"
    add(p, "TOP", "Imagetop", "Image TOP", help="Input 3 wins when it is wired.", enableExpr=on)
    add(p, "Int", "Imagesize", "Image Size", 512, "Longest side in pixels.", enableExpr=on, **limits(280, 1568))
    menu(p, "Imageformat", "Image Format", [("jpg", "JPEG"), ("png", "PNG")], "jpg", enableExpr=on)
    add(p, "Int", "Jpegquality", "JPEG Quality", 80, enableExpr=on + " and me.par.Imageformat == 'jpg'",
        **limits(1, 100))
    add(p, "Toggle", "Boxautopresence", "Check Box Presence", True,
        "Box always answers with a box, also when there is nothing. This asks a hidden yes/no question too.",
        enableExpr=on)

    p = comp.appendCustomPage("Debug")
    add(p, "Toggle", "Cache", "Cache", True, "Do not ask twice about the same state.")
    add(p, "Pulse", "Clearcache", "Clear Cache")
    add(p, "Float", "Timeout", "Timeout", 10.0, "Seconds to wait for an answer.", **limits(1, 120))
    add(p, "Toggle", "Logrequests", "Log Requests", False,
        "Writes what is sent and received to output 3. The log is saved with your project.")
    add(p, "Int", "Loglength", "Log Length", 100, "Rows to keep.", **limits(1, slider=1000))
    add(p, "Str", "Version", "Version", version, readOnly=True)
    comp.sortCustomPages("Decide", "Questions", "State", "Provider", "Danger Zone", "Debug")

    # ---- Network ----------------------------------------------------------
    def node(kind, name, x, y, viewer=True):
        o = comp.create(kind, name)
        for docked in list(o.docked):
            docked.destroy()
        o.nodeX, o.nodeY, o.viewer = x, y, viewer
        return o

    def script(kind, name, source, x, y):
        dat = node(kind, name, x, y)
        dat.text = read(source)
        dat.par.language = "python"
        return dat

    # For people and AI agents that look inside
    about = node(textDAT, "about", 0, 125)
    about.text = read("about.md")

    for i, (kind, name, label) in enumerate([(inDAT, "in_state", "State"), (inCHOP, "in_values", "Values"),
                                             (inTOP, "in_image", "Image")]):
        o = node(kind, name, 0, -125 * i)
        o.par.label, o.par.connectorder = label, i
    select = node(selectTOP, "select_image", 175, -250, viewer=False)
    select.par.top.expr = "op('in_image') if parent().inputConnectors[2].connections else parent().par.Imagetop.eval()"
    for name, y, mode, size in (("fit_image", -250, "fitbest", 512), ("small_image", -375, "fill", 16)):
        o = node(fitTOP, name, 350, y, viewer=False)
        o.par.fit, o.par.outputresolution = mode, "custom"
        o.par.resolutionw = o.par.resolutionh = size
        o.par.bgcolora = 1
        o.inputConnectors[0].connect(select)

    channels = node(scriptCHOP, "script_channels", 700, 0)
    answers, log = node(tableDAT, "table_answers", 700, -125), node(tableDAT, "table_log", 700, -250)
    log.clear()
    log.appendRow(["timestamp", "kind", "text"])
    for i, (kind, name, source, label) in enumerate([(outCHOP, "out_channels", channels, "Channels"),
                                                     (outDAT, "out_answers", answers, "Answers"),
                                                     (outDAT, "out_log", log, "Log")]):
        o = node(kind, name, 875, -125 * i)
        o.par.label, o.par.connectorder = label, i
        o.inputConnectors[0].connect(source)
    comp.par.opviewer, comp.viewer = "./out_channels", True  # the node shows its channels

    for i, name in enumerate(MODULES):
        script(textDAT, name, name + ".py", -400, -125 * i)
    script(textDAT, "callbacks_template", "callbacks_template.py", -225, -750)

    comp.seq["ext"].numBlocks = max(comp.seq["ext"].numBlocks, 1)
    comp.par.ext0object = "op('./touchdecision_ext').module.TouchDecisionExt(me)"
    comp.par.ext0name = "TouchDecisionExt"
    comp.par.ext0promote = True
    comp.initializeExtensions()

    channels.par.callbacks = script(textDAT, "script_channels_callbacks", "script_channels.py", 700, 125)
    pe = script(parameterexecuteDAT, "on_parameter", "on_parameter.py", -225, 0)
    pe.par.op, pe.par.pars = "..", "*"
    pe.par.custom, pe.par.builtin, pe.par.valuechange, pe.par.onpulse = True, False, True, True
    de = script(datexecuteDAT, "on_questions_table", "on_questions_table.py", -225, -125)
    de.par.dat.expr = "parent().par.Questionsdat.eval() or ''"
    de.par.tablechange = True
    script(executeDAT, "on_frame", "on_frame.py", -225, -250).par.framestart = True

    if export:
        path = os.path.join(ROOT, "TouchDecision.tox")
        comp.save(path)
        write_manifest(path, version, comp)
        print("Saved %s, version %s" % (path, version))
    return comp


if not os.environ.get("TOUCHDECISION_NO_BUILD"):
    build_touchdecision()
