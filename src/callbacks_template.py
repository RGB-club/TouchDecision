# Called by TouchDecision on the main thread. Delete what you do not need.


def onDecision(comp, name, qtype, answer, probs, raw):
    """Once per question, for every answer.

    comp    the TouchDecision COMP
    name    the question's name
    qtype   'noul', 'choice', 'score' or 'box'
    answer  'yes' or 'no', the option, the level, 'x0 y0 x1 y1' or 'not found'
    probs   probability per option
    raw     the answer as Jev sent it
    """
    return


def onGateChange(comp, name, state):
    """A yes/no question crossed its threshold. state is True or False."""
    return


def onError(comp, code, message):
    """code is 'auth', 'quota', 'timeout', 'validation' or 'provider'."""
    return
