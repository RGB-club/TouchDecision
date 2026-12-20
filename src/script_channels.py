def onCook(scriptOp):
    comp = parent()
    comp.Revision.val       # cook again when the extension publishes
    scriptOp.clear()
    scriptOp.numSamples = 1
    for name, value in comp.Channels().items():
        scriptOp.appendChan(name)[0] = value
