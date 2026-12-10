"""Auditable HTTP snapshots: verified TLS, bounded requests and source cooldowns."""

import hashlib
import json
import re
import time
import os
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit

from .validation import ValidationError


def dump_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def js_json(script, name):
    """Parse only a named JSON literal. Never run downloaded JavaScript."""
    match = re.search(r"\bvar\s+" + re.escape(name) + r"\s*=\s*", script)
    if not match:
        raise ValidationError(f"Missing upstream variable: {name}")
    try:
        return json.JSONDecoder().raw_decode(script[match.end():])[0]
    except ValueError as exc:
        raise ValidationError(f"{name} is not a JSON literal") from exc


class SnapshotClient:
    def __init__(self, root, minimum_interval=4.0):
        import requests
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.minimum_interval = minimum_interval
        self.last_started = {}
        self.records = []
        self.state_path = self.root.parent / "source-cooldown.json"

    @staticmethod
    def group(url):
        host = urlsplit(url).hostname or ""
        return "eastmoney_push2" if "push2" in host and host.endswith("eastmoney.com") else host

    def _cooldown(self, group, seconds):
        state = json.loads(self.state_path.read_text()) if self.state_path.exists() else {}
        state[group] = time.time() + seconds
        dump_json(self.state_path, state)

    def get(self, key, url, params=None, headers=None):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", key):
            raise ValidationError("Invalid source snapshot key")
        raw_path = self.root / (key + ".raw")
        meta_path = self.root / (key + ".json")
        if raw_path.exists() and meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            raw = raw_path.read_bytes()
            if meta.get("url") != url or meta.get("parameters", {}) != (params or {}):
                raise ValidationError("Snapshot key reused for different request parameters")
            if meta.get("sha256") != hashlib.sha256(raw).hexdigest():
                raise ValidationError("Cached upstream snapshot hash mismatch")
            self.records.append(meta)
            return raw
        group = self.group(url)
        state = json.loads(self.state_path.read_text()) if self.state_path.exists() else {}
        if state.get(group, 0) > time.time():
            raise ValidationError(f"Source {group} is cooling down; use an independent provider")
        time.sleep(max(0, self.minimum_interval - (time.monotonic() - self.last_started.get(group, 0))))
        self.last_started[group] = time.monotonic()
        started = time.monotonic()
        record = {"key": key, "url": url, "parameters": params or {}, "status_code": None,
                  "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
                  "tls_verified": urlsplit(url).scheme == "https"}
        try:
            response = self.session.get(url, params=params, headers=headers, timeout=(8, 20), verify=True)
            record.update(status_code=response.status_code, final_url=response.url,
                          content_type=response.headers.get("Content-Type"))
            if response.status_code in (403, 412, 429):
                retry = response.headers.get("Retry-After", "900")
                try:
                    delay = float(retry)
                except ValueError:
                    try:
                        delay = (parsedate_to_datetime(retry) - datetime.now(timezone.utc)).total_seconds()
                    except (TypeError, ValueError):
                        delay = 900
                self._cooldown(group, max(900, delay))
            response.raise_for_status()
            raw = response.content
            record.update(sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
            raw_path.write_bytes(raw)
            return raw
        except Exception as exc:
            record["error_type"] = type(exc).__name__
            if group == "eastmoney_push2":
                self._cooldown(group, 900)
            raise
        finally:
            record["elapsed_seconds"] = round(time.monotonic() - started, 4)
            self.records.append(record)
            dump_json(meta_path, record)

    def text(self, key, url, params=None, headers=None):
        return self.get(key, url, params, headers).decode("utf-8-sig")

    def json(self, key, url, params=None, headers=None):
        return json.loads(self.text(key, url, params, headers))

    def ak_call(self, key, function, **parameters):
        """Capture AKShare HTTP without trusting its legacy TLS/retry defaults."""
        import requests
        cached = self.root / (key + ".normalized.json")
        if cached.exists():
            return json.loads(cached.read_text(encoding="utf-8"))
        original_get = requests.get
        original_request = requests.sessions.Session.request
        counter = [0]
        client = self

        def captured_request(session, method, url, **kwargs):
            if method.upper() != "GET":
                raise ValidationError("Only public read-only GET is permitted for these adapters")
            if counter[0] >= 12:
                raise ValidationError("Adapter request cap reached; use a date-bounded direct API")
            identity = json.dumps({"url": url, "params": kwargs.get("params") or {}}, sort_keys=True, ensure_ascii=True)
            part = key + "-" + hashlib.sha256(identity.encode()).hexdigest()[:12]
            counter[0] += 1
            raw = client.get(part, url, kwargs.get("params"), kwargs.get("headers"))
            response = requests.Response()
            response._content = raw
            response.status_code = 200
            meta = client.records[-1]
            response.url = meta.get("final_url", url)
            response.headers["Content-Type"] = meta.get("content_type") or ""
            response.encoding = requests.utils.get_encoding_from_headers(response.headers)
            return response

        # client.get uses its own session; bypass the interception for that session.
        def route(session, method, url, **kwargs):
            if session is client.session:
                return original_request(session, method, url, **kwargs)
            return captured_request(session, method, url, **kwargs)

        requests.sessions.Session.request = route
        try:
            frame = function(**parameters)
            if counter[0] == 0:
                raise ValidationError("Adapter did not provide an auditable HTTP request")
            records = json.loads(frame.to_json(orient="records", date_format="iso", force_ascii=False))
            if not records:
                raise ValidationError("Public source returned no records")
            dump_json(cached, records)
            return records
        finally:
            requests.sessions.Session.request = original_request
