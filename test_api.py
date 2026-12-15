"""Send one small request to Groq and print the reply, token usage and rate-limit headers.

Setup on Windows (PowerShell):
    setx GROQ_API_KEY "your-groq-api-key"
    then close the terminal and open a new one (setx only affects new terminals).
Run:
    python test_api.py

Uses only the standard library. Never paste your key into a chat or commit it to git.
Optional: set GROQ_MODEL to try another model name.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

URL = os.environ.get("GROQ_URL", "https://api.groq.com/openai/v1/chat/completions")
MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")

key = os.environ.get("GROQ_API_KEY")
if not key:
    sys.exit("GROQ_API_KEY is not set. See the setup steps at the top of this file.")

payload = {
    "model": MODEL,
    "messages": [{
        "role": "user",
        "content": "Reply with the word OK on the first line. On the second line write a Python one-liner "
                   "that sums the numbers 1 to 10.",
    }],
    "temperature": 0,
    "max_tokens": 1000,
}
req = urllib.request.Request(
    URL,
    data=json.dumps(payload).encode(),
    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "cs680-project/0.1"},
    method="POST",
)

t0 = time.perf_counter()
try:
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = json.loads(resp.read())
        headers = resp.headers
except urllib.error.HTTPError as e:
    print(f"HTTP error {e.code}")
    print(e.read().decode(errors="replace")[:600])
    print("401 means the key is wrong or not set in this terminal. 429 means a rate limit. 404 means a bad model name.")
    sys.exit(1)
except urllib.error.URLError as e:
    sys.exit(f"Could not reach the API: {e.reason}")
latency = time.perf_counter() - t0

choice = body["choices"][0]
print(f"model:         {body.get('model', MODEL)}")
print(f"latency:       {latency:.2f} s")
print(f"finish_reason: {choice.get('finish_reason')}")
print("reply:")
print("    " + (choice["message"].get("content") or "(empty: the model may have used all tokens thinking)").replace("\n", "\n    "))
usage = body.get("usage", {})
print(f"tokens:        prompt={usage.get('prompt_tokens')} completion={usage.get('completion_tokens')} total={usage.get('total_tokens')}")
print("rate-limit headers:")
found = False
for name, value in headers.items():
    if name.lower().startswith("x-ratelimit") or name.lower() == "retry-after":
        print(f"    {name}: {value}")
        found = True
if not found:
    print("    (none returned)")
print("\nIt works. Paste this output back, but do not include your key.")
