"""Builds examples/*.tox from TouchDecision.tox. Run it in TouchDesigner's Textport:

  f = r'C:/path/to/touchdecision/tools/build_examples.py'
  exec(compile(open(f, encoding='utf-8').read(), f, 'exec'))
"""

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath((lambda: 0).__code__.co_filename)))


def build_examples(parent_path="/project1"):
    home = op(parent_path)

    def start(name, note):
        if home.op(name) is not None:
            home.op(name).destroy()
        base = home.create(baseCOMP, name)
        text = base.create(textDAT, "read_me")
        text.text, text.nodeX, text.nodeY, text.viewer = note, -350, 200, True
        comp = base.loadTox(os.path.join(ROOT, "TouchDecision.tox"))
        comp.nodeX, comp.nodeY, comp.viewer = 0, 0, True
        out = base.create(nullCHOP, "null_decisions")
        out.nodeX, out.nodeY, out.viewer = 250, 0, True
        out.inputConnectors[0].connect(comp.outputConnectors[0])
        return base, comp, out

    def questions(comp, *rows):
        comp.seq.Q.numBlocks = len(rows)
        for i, row in enumerate(rows):
            for field, value in zip(("name", "type", "instructions", "options"), row):
                comp.par["Q%d%s" % (i, field)] = value

    # 1. Numbers in, a scene number out
    base, comp, out = start("example_weather", (
        "Move the sliders of constant_weather. Jev decides which scene fits and\n"
        "switch_scene follows.\n\n"
        "1. touchDecision > Provider: set your key, press Test Connection\n"
        "2. touchDecision > Decide: switch Active on"))
    values = base.create(constantCHOP, "constant_weather")
    values.nodeX, values.nodeY, values.viewer = -350, 0, True
    values.seq.const.numBlocks = 3
    for i, (name, value) in enumerate((("temperature_celsius", 24), ("wind_kmh", 5), ("rain_mm", 0))):
        values.par["const%dname" % i], values.par["const%dvalue" % i] = name, value
    comp.inputConnectors[1].connect(values)
    comp.par.Context = "Current weather at an open-air stage."
    comp.par.Mode = "change"
    questions(comp, ("safe", "noul", "Is it safe to keep the inflatable sculptures up?"),
              ("scene", "choice", "Which visual scene fits the weather?", "sunny, stormy, rainy"),
              ("comfort", "score", "How comfortable is the audience?", "miserable, okay, great"))
    switch = base.create(switchTOP, "switch_scene")
    switch.nodeX, switch.nodeY, switch.viewer = 450, -200, True
    for i, (name, rgb) in enumerate((("sunny", (1, .75, .1)), ("stormy", (.25, .2, .45)), ("rainy", (.15, .4, .6)))):
        colour = base.create(constantTOP, "constant_" + name)
        colour.nodeX, colour.nodeY, colour.viewer = 250, -125 * (i + 1), True
        colour.par.colorr, colour.par.colorg, colour.par.colorb = rgb
        switch.inputConnectors[i].connect(colour)
    switch.par.index.expr = "op('null_decisions')['scene_index']"
    base.save(os.path.join(ROOT, "examples", "weather.tox"))

    # 2. A webcam: is someone there, and where
    base, comp, out = start("example_webcam", (
        "Is a person in front of the camera, and where is the face?\n\n"
        "This sends camera pictures to the provider. Tell the people in front of it.\n\n"
        "1. videodevin_camera: choose your camera, switch Active on\n"
        "2. touchDecision > Provider: set your key, press Test Connection\n"
        "3. touchDecision > Decide: switch Active on"))
    camera = base.create(videodeviceinTOP, "videodevin_camera")
    camera.nodeX, camera.nodeY, camera.viewer = -350, 0, True
    camera.par.active = False
    comp.inputConnectors[2].connect(camera)
    comp.par.Enableimages = True
    comp.par.Mode, comp.par.Interval = "interval", 5
    questions(comp, ("person", "noul", "Is a person in front of the camera?"),
              ("face", "box", "The face of the person closest to the camera"))
    base.save(os.path.join(ROOT, "examples", "webcam.tox"))
    print("Saved the examples")


build_examples()
