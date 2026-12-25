# Outputs

| Output | Contents |
| --- | --- |
| 1 Channels (CHOP) | Every answer and the status channels, one sample each |
| 2 Answers (DAT) | One row per question, readable |
| 3 Log (DAT) | Requests and responses, when *Log Requests* is on |

The channels exist as soon as the questions are valid, so you can wire them before
the first answer. Values stay until the next answer, also after an error.

## Channels per question

`<name>` is the name of the question, `<option>` the option or level with
underscores instead of spaces.

| Type | Channels |
| --- | --- |
| Yes / No | `<name>_p_yes` probability 0 to 1 · `<name>_gate` 0 or 1 |
| Choice | `<name>_index` the winning option, from 0 · `<name>_confidence` · `<name>_p_<option>` one per option |
| Score | `<name>_value` position from 0 (first level) to 1 (last) · `<name>_level` the most likely level, from 0 · `<name>_confidence` · `<name>_p_<level>` one per level |
| Box | `<name>_x0 _y0 _x1 _y1` corners · `_cx _cy` centre · `_w _h` size · `_confidence` · `<name>_present` 0 or 1 |

Every question also has `<name>_changed`. It is 1 for one frame when the gate, the
option, the level or the presence changed. The first answer does not count as a
change.

**Box coordinates** are TouchDesigner UVs of your picture: 0 to 1, origin at the
bottom left. Jev always returns a box, also when there is nothing to find, so
TouchDecision asks a hidden yes/no question along with it. While `present` is 0 the
box keeps its last position.

## Status channels

| Channel | Meaning |
| --- | --- |
| `busy` | 1 while a request is running |
| `stale` | whole seconds since the last answer |
| `latency` | seconds the last request took, 0 when the answer came from the cache |
| `cost`, `cost_total` | US dollars, last request and since loading. 0 with ChopChat |
| `quota` | ChopChat: what is left of today's allowance, 1 to 0 |
| `error` | 1 after a failed request, until one works or you change a parameter |
| `requests` | number of answered requests since loading |

## Callbacks

Press *Create Callbacks DAT* to get a Text DAT with these functions. They run on
the main thread.

```python
def onDecision(comp, name, qtype, answer, probs, raw):
    # once per question for every answer, e.g. ('scene', 'choice', 'crowd', {...})
    return

def onGateChange(comp, name, state):
    # a yes/no question crossed its threshold
    return

def onError(comp, code, message):
    return
```

From your own scripts: `op('touchDecision').Decide()` asks now, and
`op('touchDecision').Channels()` returns all channels as a dictionary.

## Errors

The message is in *Status* and on the component. When the last free decision of the day
is used, the component shows a warning until the allowance resets, and the outputs keep
the last answer. In TouchDesigner builds without script warnings only *Status* and `quota` say so.

| Code | Why | What happens |
| --- | --- | --- |
| `auth` | no key, or the key was refused | stops until you change a parameter or press *Decide* |
| `quota` | allowance or credit used up, or too many requests | waits as long as the provider asks for |
| `timeout` | no answer within *Timeout* | tries again at the next trigger |
| `validation` | the question, state or picture does not fit | waits 2, 4, 8 … up to 60 seconds between tries |
| `provider` | no connection, or the provider has a problem | the same |
