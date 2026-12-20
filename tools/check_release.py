"""Refuses a release whose .tox is old, switched on, or carries a key.

  python tools/check_release.py [tag]
"""

import hashlib
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def problems(tag=""):
    scope, build = {}, {}
    exec((ROOT / "src" / "decision_version.py").read_text(encoding="utf-8"), scope)
    os.environ["TOUCHDECISION_NO_BUILD"] = "1"
    path = str(ROOT / "build_touchdecision.py")
    exec(compile(pathlib.Path(path).read_text(encoding="utf-8"), path, "exec"), build)
    version, found = scope["VERSION"], []
    try:
        manifest = json.loads((ROOT / "TouchDecision.tox.json").read_text(encoding="utf-8"))
        sha = hashlib.sha256((ROOT / "TouchDecision.tox").read_bytes()).hexdigest()
    except (OSError, ValueError) as exc:
        return ["TouchDecision.tox or its .json cannot be read: %s" % exc]
    if tag and tag != "v" + version:
        found.append("the tag is %s, the version is %s" % (tag, version))
    if manifest.get("version") != version:
        found.append("the .tox is version %s, the sources are %s" % (manifest.get("version"), version))
    if manifest.get("sha256") != sha:
        found.append("the .tox is not the one the build wrote")
    if manifest.get("sources") != build["source_hash"]():
        found.append("the sources changed after the build, run build_touchdecision.py again")
    if manifest.get("active") is not False:
        found.append("the .tox ships with Active on")
    if manifest.get("apikey") is not False:
        found.append("the .tox carries an API key")
    if "## %s" % version not in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"):
        found.append("CHANGELOG.md has no entry for %s" % version)
    return found


if __name__ == "__main__":
    bad = problems(sys.argv[1] if len(sys.argv) > 1 else "")
    for line in bad:
        print("NOT RELEASABLE: " + line)
    sys.exit(bool(bad))
