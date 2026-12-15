"""Minimal Groq chat client (standard library only) with rate-limit pacing and retries."""
import json
import os
import re
import time
import urllib.error
import urllib.request

URL = os.environ.get("GROQ_URL", "https://api.groq.com/openai/v1/chat/completions")


class DailyLimit(Exception):
    """The daily request or token allowance is used up. Resume tomorrow."""


def parse_duration(text):
    """Turn '1m26.4s', '2.227s' or '250ms' into seconds."""
    if not text:
        return None
    total = 0.0
    for num, unit in re.findall(r"([\d.]+)(ms|h|m|s)", str(text)):
        total += float(num) * {"ms": 0.001, "s": 1.0, "m": 60.0, "h": 3600.0}[unit]
    return total


class GroqClient:
    def __init__(self, model, temperature=0.7, max_tokens=2500, reasoning_effort=None):
        self.key = os.environ.get("GROQ_API_KEY")
        if not self.key:
            raise SystemExit("GROQ_API_KEY is not set. Run setx GROQ_API_KEY \"...\" and open a new terminal.")
        self.model, self.temperature = model, temperature
        self.max_tokens, self.reasoning_effort = max_tokens, reasoning_effort
        self.remaining_tokens = None
        self.reset_tokens = None

    def _update(self, headers):
        if headers is None:
            return
        rem = headers.get("x-ratelimit-remaining-tokens")
        if rem is not None and str(rem).isdigit():
            self.remaining_tokens = int(rem)
        self.reset_tokens = parse_duration(headers.get("x-ratelimit-reset-tokens"))

    def chat(self, messages, max_retries=6):
        payload = {"model": self.model, "messages": messages,
                   "temperature": self.temperature, "max_tokens": self.max_tokens}
        if self.reasoning_effort:
            payload["reasoning_effort"] = self.reasoning_effort
        data = json.dumps(payload).encode()
        est = sum(len(m["content"]) for m in messages) // 3 + self.max_tokens
        for attempt in range(max_retries):
            if self.remaining_tokens is not None and self.remaining_tokens < est:
                time.sleep((self.reset_tokens or 10.0) + 0.5)
            req = urllib.request.Request(URL, data=data, method="POST", headers={
                "Authorization": f"Bearer {self.key}", "Content-Type": "application/json",
                "User-Agent": "cs680-project/0.1"})
            t0 = time.perf_counter()
            try:
                with urllib.request.urlopen(req, timeout=180) as resp:
                    body = json.loads(resp.read())
                    self._update(resp.headers)
                choice = body["choices"][0]
                return {"content": choice["message"].get("content") or "",
                        "finish_reason": choice.get("finish_reason"),
                        "usage": body.get("usage", {}), "model": body.get("model", self.model),
                        "latency_s": time.perf_counter() - t0}
            except urllib.error.HTTPError as e:
                text = e.read().decode(errors="replace")
                self._update(e.headers)
                if e.code == 429:
                    low = text.lower()
                    if "per day" in low or "(tpd)" in low or "(rpd)" in low:
                        raise DailyLimit(text[:300])
                    ra = e.headers.get("retry-after")
                    wait = float(ra) if ra and ra.replace(".", "", 1).isdigit() else (parse_duration(ra) or 15.0)
                    time.sleep(wait + 1.0)
                    continue
                if e.code >= 500:
                    time.sleep(2 ** attempt)
                    continue
                raise RuntimeError(f"HTTP {e.code}: {text[:400]}")
            except urllib.error.URLError:
                time.sleep(2 ** attempt)
        raise RuntimeError("gave up after repeated failures")
