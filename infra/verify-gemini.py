"""Verify one Gemini call AFTER the operator confirms Free tier. Never print the key."""
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

key_file, model = sys.argv[1:]
if not re.fullmatch(r"[a-zA-Z0-9._-]+", model):
    raise SystemExit("Invalid model ID")
request = Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
    data=json.dumps({"contents": [{"parts": [{"text": 'Return JSON: {"ok": true}'}]}],
                     "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 256}}).encode(),
    headers={"x-goog-api-key": Path(key_file).read_text().strip(), "Content-Type": "application/json"})
try:
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
except HTTPError as error:
    raise SystemExit(f"Gemini check failed (HTTP {error.code}). Check key, model availability and free quota in AI Studio. No infrastructure created.") from None
except (URLError, TimeoutError):
    raise SystemExit("Gemini connection failed. No infrastructure created. Check connectivity and retry.") from None
parts = result.get("candidates", [{}])[0].get("content", {}).get("parts", [])
text = "".join(part.get("text", "") for part in parts if not part.get("thought"))
try:
    assert json.loads(text).get("ok") is True
except (ValueError, AssertionError, AttributeError):
    raise SystemExit("Gemini did not return the expected JSON. Check the selected model before provisioning.") from None
print("Gemini API authentication and JSON generation verified. Billing tier still requires your AI Studio confirmation.")
