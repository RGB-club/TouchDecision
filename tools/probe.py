"""Asks a provider one question of each type and prints the raw answers.

  python tools/probe.py typesafe [model] [picture.jpg]

The key comes from the provider's environment variable (TYPESAFE_API_KEY,
OPENROUTER_API_KEY, CHOPCHAT_API_KEY). With a picture it also asks for a box.
"""

import base64
import json
import pathlib
import sys
import uuid

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import decision_client as client  # noqa: E402
import decision_questions as dq  # noqa: E402
import decision_state as ds  # noqa: E402


def main(provider="typesafe", model="", picture=""):
    preset = client.PROVIDERS[provider]
    model = model or preset["models"][0]
    questions = [dq.question("wet", "noul", "Is it raining?"),
                 dq.question("scene", "choice", "Which scene fits?", "sunny, rainy"),
                 dq.question("mood", "score", "How cheerful is it?", "gloomy, neutral, cheerful")]
    body, name = {"model": model}, None
    if picture:
        path, name = pathlib.Path(picture), uuid.uuid4().hex
        questions.append(dq.question("thing", "box", "The main object"))
        body["assets"] = {name: {"type": "image", "format": path.suffix.lower().lstrip("."),
                                 "data_base64": base64.b64encode(path.read_bytes()).decode()}}
    body["state"] = ds.build("Weather at the stage.", "Heavy rain since noon.", {"temperature": 11}, name)
    body["questions"] = dq.wire(questions)
    try:
        result = client.decide(provider, client.endpoint(provider),
                               client.resolve_key("env", env=preset["env"]), body, 30)
    except client.DecisionError as exc:
        sys.exit("%s: %s" % (exc.code, exc.message))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:])
