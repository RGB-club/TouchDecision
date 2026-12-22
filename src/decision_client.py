"""Providers, keys and the HTTP request. Runs on the worker thread: no TouchDesigner here."""

import functools
import ipaddress
import json
import os
import re
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

USD_PER_INPUT_TOKEN = 0.042 / 1e6       # TypeSafe list price, answers are free
JEV = ["jev-1.16.0", "jev-1.14.0", "jev-1.13.0"]

PROVIDERS = {
    "chopchat": {"label": "ChopChat", "base": "https://knowledge.chopchat.io", "path": "/v1/decide",
                 "env": "CHOPCHAT_API_KEY", "models": JEV, "max_side": 1024},
    "typesafe": {"label": "TypeSafe", "base": "https://api.typesafe.ai", "path": "/v1/systemone",
                 "env": "TYPESAFE_API_KEY", "models": JEV},
    "openrouter": {"label": "OpenRouter", "base": "https://openrouter.ai/api", "path": "/v1/systemone",
                   "env": "OPENROUTER_API_KEY", "models": ["typesafe/jev-1.14", "typesafe/jev-1.13"]},
    "custom": {"label": "Custom", "base": "", "path": "/v1/systemone",
               "env": "TOUCHDECISION_KEY", "models": JEV},
}


class DecisionError(Exception):
    """code is one of: auth, quota, timeout, validation, provider."""

    def __init__(self, code, message, retry_after=None):
        Exception.__init__(self, message)
        self.code, self.message, self.retry_after = code, message, retry_after


def check_model(model):
    model = str(model).strip()
    if not model:
        raise DecisionError("validation", "no model is set")
    if model.endswith(("-latest", "-preview")):
        raise DecisionError("validation", "%s changes without notice, pick a fixed version" % model)
    return model


def resolve_key(source, env="", path="", value=""):
    """The API key from an environment variable, a file or the parameter."""
    if source == "env":
        key, where = os.environ.get(env.strip(), ""), "environment variable %s" % (env or "(no name)")
    elif source == "file":
        where = "key file %s" % (path or "(not set)")
        try:
            with open(os.path.expanduser(path), encoding="utf-8-sig") as f:
                key = f.readline()
        except (OSError, UnicodeError):
            key = ""
    else:
        key, where = value, "API Key parameter"
    key = key.strip()
    if not key:
        raise DecisionError("auth", "no API key: the %s is empty" % where)
    if not key.isascii() or not key.isprintable() or " " in key:
        raise DecisionError("auth", "the %s does not hold a valid API key" % where)
    return key


def endpoint(provider, base=""):
    preset = PROVIDERS[provider]
    base = (preset["base"] or str(base)).strip().rstrip("/")
    parts = urllib.parse.urlsplit(base)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise DecisionError("validation", "the Base URL must start with https://")
    if parts.scheme == "http" and not _local(parts.hostname):
        raise DecisionError("validation", "http:// is only allowed on your own network, use https://")
    if base.endswith(("/v1/systemone", "/v1/decide")):
        return base
    return base + preset["path"]


def _local(host):
    if host == "localhost" or host.endswith(".local") or host == "host.docker.internal":
        return True
    try:
        return ipaddress.ip_address(host).is_private
    except ValueError:
        return False


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect would carry the key to another address."""

    def redirect_request(self, *args, **kwargs):
        return None


@functools.lru_cache(maxsize=1)         # reading the certificates holds up TouchDesigner for a frame
def _opener():
    context = ssl.create_default_context()
    try:                                # macOS: Python finds no system certificates
        import certifi
        context.load_verify_locations(certifi.where())
    except Exception:
        pass
    return urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=context))


def _message(raw):
    """The human part of an error body."""
    try:
        body = json.loads(raw)
    except ValueError:
        return ""
    if not isinstance(body, dict):
        return ""
    detail = body.get("detail", body.get("error", body.get("message", "")))
    if isinstance(detail, list) and detail and isinstance(detail[0], dict):
        return "%s: %s" % (".".join(str(p) for p in detail[0].get("loc") or []), detail[0].get("msg"))
    if isinstance(detail, dict):
        detail = detail.get("message", "")
    return detail if isinstance(detail, str) else ""


def _seconds(value):
    try:
        return max(float(value), 0.0)
    except (TypeError, ValueError):
        return None


def _http_error(status, raw, headers):
    message = _message(raw)[:300]
    retry = _seconds(headers.get("Retry-After"))
    if status in (401, 403):
        return DecisionError("auth", message or "the API key was refused")
    if status == 402:
        return DecisionError("quota", message or "the account is out of credit", retry)
    if status == 429:
        return DecisionError("quota", message or "too many requests", retry)
    if status in (400, 404, 413, 422):
        return DecisionError("validation", message or "the request was refused (%d)" % status)
    if 300 <= status < 400:
        return DecisionError("validation", "the address redirects, enter the final one")
    return DecisionError("provider", message or "the provider answered with error %d" % status, retry)


def decide(provider, url, key, body, timeout=10.0):
    """Send one request. Returns the result as a dict or raises DecisionError."""
    headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json",
               "Accept": "application/json", "User-Agent": "TouchDecision"}
    kinds = [q["type"] for q in body["questions"].values()]
    if body.get("assets") or "box" in kinds:
        headers["TypeSafe-Danger-Zone-Images"] = "true"
    data = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8", "replace")
    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    started = time.monotonic()
    try:
        with _opener().open(request, timeout=timeout) as response:
            raw, reply = response.read(), response.headers
    except urllib.error.HTTPError as exc:
        try:
            error = exc.read(65536)
        except Exception:
            error = b""
        failure = _http_error(exc.code, error, exc.headers or {})
        failure.message = failure.message.replace(key, "[key]")
        raise failure
    except (TimeoutError, socket.timeout):
        raise DecisionError("timeout", "no answer within %g s" % timeout)
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, (TimeoutError, socket.timeout)):
            raise DecisionError("timeout", "no answer within %g s" % timeout)
        raise DecisionError("provider", "no connection: %s" % exc.reason)
    except Exception as exc:
        raise DecisionError("provider", "no connection: %s" % type(exc).__name__)
    latency = time.monotonic() - started
    try:
        payload = json.loads(raw)
        answers = payload["answers"]
        if not isinstance(answers, dict):
            raise TypeError
    except (ValueError, KeyError, TypeError):
        raise DecisionError("provider", "the provider sent an answer that cannot be read")
    usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else {}
    return {"answers": answers, "model": str(payload.get("model") or body["model"]),
            "latency": latency, "cost": _cost(provider, usage), "quota": _quota(reply),
            "usage": usage, "raw": payload}


def _cost(provider, usage):
    """US dollars. The ChopChat allowance is free."""
    if provider == "chopchat":
        return 0.0
    cost = _seconds(usage.get("cost"))
    return cost if cost is not None else (_seconds(usage.get("input_tokens")) or 0.0) * USD_PER_INPUT_TOKEN


def _quota(headers):
    """(remaining 0-1, seconds until the reset), or None without a limit."""
    limit, left = _seconds(headers.get("X-Decide-Limit")), _seconds(headers.get("X-Decide-Remaining"))
    if not limit or left is None:
        return None
    return min(left / limit, 1.0), _seconds(headers.get("X-Decide-Reset"))


_DATA = re.compile(r'("data_base64"\s*:\s*")[^"]*(")')


def loggable(body):
    """Request JSON for the log, with the image replaced by its size."""
    def size(match):
        return "%s<%d KB>%s" % (match.group(1), (len(match.group(0)) * 3 // 4) // 1024, match.group(2))
    return _DATA.sub(size, json.dumps(body, ensure_ascii=False))
