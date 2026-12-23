# Working on TouchDecision

One TouchDesigner COMP, built from text files. Keep it small: standard library
only, nothing to install, one `.tox`.

| Path | |
| --- | --- |
| `src/decision_*.py` | Plain Python without TouchDesigner: questions, state, client (providers, keys, HTTP), worker thread, outputs |
| `src/touchdecision_ext.py` | The extension. The only module that touches operators, main thread only |
| `src/on_*.py`, `src/script_channels.py`, `src/callbacks_template.py` | Small DATs |
| `src/about.md` | The `about` DAT: what an AI agent or a person reads when they look inside. Keep it in step with the parameters and channels |
| `build_touchdecision.py` | Creates parameters and network, writes `TouchDecision.tox` and its `.json` |
| `tests/test_*.py` | `python -m pytest` outside TouchDesigner |
| `tests/td_check.py` | Builds the component and checks it inside TouchDesigner against a fake Jev |
| `tools/probe.py` | One real request per question type, prints the raw answer |
| `tools/build_examples.py` | Writes `examples/*.tox` |

## Rules

- No operator is read or written from the worker thread. It gets plain data.
- Never log or print an API key. Error messages go through `decision_client`,
  which removes it.
- The shipped `.tox` has *Active* off and no key. `tools/check_release.py` enforces it.
- Names of channels and parameters are an interface: people wire to them.
- DATs import each other by name (`import decision_state`), in TouchDesigner and in
  the tests alike. Prefix new modules with `decision_`.
- Edit `src/`, then rebuild. Never edit the `.tox`.

## What we know about Jev's API

Checked live with `jev-1.16.0` on 2026-12-20.

- `POST /v1/systemone` with `{model, state, questions, assets?}`
- Choice `criteria` is an object (key to text). Score `criteria` is a list, an object
  gives 422.
- Score answers count from 0, their probabilities are keyed `"0"`, `"1"` …
- A picture goes into `assets` and is found by its key as text in the state, so the key
  is random. 280 to 1568 px per side, or it is refused. Needs the header
  `TypeSafe-Danger-Zone-Images: true`, and so does Box.
- Box counts from the top left and always returns a box. Needs 1.14.
- Never offer `jev-latest`: answers would change under a running show.

## Build and release

1. In TouchDesigner's Textport, in an empty project, run `tests/td_check.py` (the
   command is at its top). It builds the `.tox` and must end with `0 failed`. Then run
   `tools/build_examples.py`.
2. `python -m pytest`
3. Version in `src/decision_version.py` and an entry in `CHANGELOG.md` (before step 1).
4. Commit with the `.tox`, tag `v<version>`, push the tag. The workflow checks the
   `.tox` and attaches it to a GitHub release.
