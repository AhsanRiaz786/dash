"""A stand-in for Groq, Gemini and Ollama, for tests and demos.

    python tools/mock_provider.py            # http://127.0.0.1:8899

Point the server addresses in Settings, Models at it:
Groq http://127.0.0.1:8899/openai/v1, Gemini http://127.0.0.1:8899/v1beta,
Ollama http://127.0.0.1:8899, any other provider http://127.0.0.1:8899/other/v1. The key decides what happens:

    mock-good-key       answers
    mock-bad-key        refused
    mock-limit-key      over its limit
    mock-broken-key     server error
    mock-slow-key       answers after a long pause
    mock-empty-key      sends nothing back
    mock-credit-key     no money left
    mock-daily-key      used up for today
    mock-busy-key       too many people at once
    mock-region-key     not offered in this country
    mock-break-key      breaks off in the middle
    mock-picky-key      takes a question only without extra wishes

Every other company is under /at/ and its name, such as http://127.0.0.1:8899/at/claude/v1.
"""

from __future__ import annotations

import json
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ANSWERS = {
    r"hash|collision": (
        "A hash table turns each key into a number and uses that number to pick a slot, so finding "
        "a value usually takes the same short time however much you store. When two keys land in "
        "the same slot, that is a collision. Most tables keep a small list in that slot, or try "
        "the next free one. Lookups stay fast as long as the table grows before it gets crowded."),
    r"leap year": (
        "The Earth needs about six hours more than 365 days to go round the sun, so every fourth "
        "year gets one more day. Without that day the calendar would slip by about a month every "
        "hundred years, and the seasons would drift."),
    r"yourself|background": (
        "I run a busy neighbourhood shop with a team of six. I started behind the counter, so I know "
        "what a long queue feels like. Last spring I moved our orders online, and the lunch queue "
        "went away. I like finding the one change that helps everyone, and I'm looking for a bigger "
        "shop where I can do that again."),
    r"tcp|udp": (
        "TCP sets up a connection and makes sure everything arrives, in order, by sending lost "
        "pieces again. UDP just sends and moves on, so it is quicker but makes no promises. I'd "
        "use TCP for a payment or a web page, and UDP for a live call, where a late packet is "
        "worse than a missing one."),
    r"index": (
        "An index is a sorted copy of one or more columns, so the database can jump to the rows "
        "it needs instead of reading the whole table. The price is slower writes and more "
        "storage. I'd add one for columns we filter or join on often, then check the query plan "
        "to make sure it is used."),
    r"screenshot|two ?sum|selected text": (
        "Keep a table of the numbers you have already seen. For each new number, check whether "
        "the one that completes the target is in the table. That needs a single pass.\n\n"
        "```python\ndef two_sum(numbers, target):\n    seen = {}\n"
        "    for i, n in enumerate(numbers):\n        if target - n in seen:\n"
        "            return [seen[target - n], i]\n        seen[n] = i\n```\n\n"
        "**Cost:** linear time and linear space. **Mention:** repeated numbers, and no match."),
    r"release|thursday": (
        "The payment provider changes its test system on Wednesday, and we didn't want to ship the "
        "day before that. Thursday gives us one full day of tests against the new version. "
        "Nothing else in the plan has changed."),
    r"proud|busy|deliver": (
        "Last spring I moved our shop's orders online. The queue at the counter was the real problem, "
        "so I started with collection orders only and trained two people each week. After a month the "
        "queue was gone at lunch, and the team asked to add deliveries. I'm proud that they run it now."),
}
DEFAULT = (
    "Start with the short answer, then give one reason and one example. That shape works for "
    "almost any question, and it gives the other person an easy place to ask for more.")
FEEDBACK = (
    "WORKED: You gave the direct answer first and backed it with a real example.\n"
    "IMPROVE: Say what the approach costs, so they know you have weighed it.\n"
    "TRY: It's usually constant time, but if the table gets crowded it slows down, so I'd grow it early.")
PEOPLE_FEEDBACK = (
    "WORKED: You named the change you made and the size of the team.\n"
    "IMPROVE: Say what got better for customers, so the result is as clear as the work.\n"
    "TRY: Before, people waited at the counter. After we moved orders online, lunch had no queue at all.")
PEOPLE_QUESTIONS = """\
Tell me about a time you turned an unhappy customer around. | The problem, what you did, the result
How do you plan the week when two people call in sick? | Priorities, fair swaps, asking early
What would you change in your first month here? | Listen first, one small win, a reason
How do you tell someone their work is not good enough? | In private, one example, a next step
Which numbers do you look at every morning? | Two or three, and what you do with them
How do you keep a team of six motivated in a quiet season? | Real tasks, training, honest news"""
QUESTIONS = """\
How would you keep a booking service fast when many teams use it at once? | Limits, caching, measuring first
Tell me about a time you changed a design after hearing from users. | What changed, why, the result
How do you decide what to test first in a new feature? | Risk, cost of failure, speed
What would you check before adding an index to a large table? | Query plan, write cost, size
How would you explain a slow page to someone outside engineering? | Plain words, impact, next step
What makes an API pleasant to work with? | Names, errors, examples, stability"""
MODELS = {"groq": ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b", "whisper-large-v3"],
          "gemini": ["gemini-3.8-flash", "gemini-3.5-flash-lite"], "ollama": ["llama3.2:3b"], "other": ["mock-small", "mock-large"]}
COMPANY_MODELS = {
    "openai": ["gpt-6.1-terra", "gpt-6.3-astra", "gpt-4o", "gpt-6.2-sol-pro", "gpt-realtime-2", "text-embedding-3-small"],
    "claude": ["claude-opus-5-6", "claude-sonnet-5-6", "claude-haiku-4-5"], "openrouter": [],
    "deepseek": ["deepseek-flash", "deepseek-v4-pro"], "cohere": ["command-a-plus-05-2026", "embed-v5"],
    "opencode": ["deepseek-v4.1-flash", "kimi-k3.1-pro", "gpt-6-luna", "hy4-flash-free"]}
FAULTS = {"mock-bad-key": (401, "Invalid API Key"), "mock-limit-key": (429, "Rate limit reached"),
          "mock-broken-key": (503, "Service unavailable"),
          "mock-credit-key": (402, "Insufficient Balance"),
          "mock-daily-key": (429, "Rate limit reached on requests per day (RPD). Please try again in 2h13m5.5s."),
          "mock-busy-key": (529, "Overloaded"),
          "mock-region-key": (403, "Country, region, or territory not supported")}
WISHES = ("temperature", "reasoning_effort", "reasoning", "thinking", "output_config", "fallbacks")


PLAN = (
    "I know nothing about you yet, so here is a plan to fill in rather than an answer.\n\n"
    "- **Now:** I am a [your current role], and I spend most of my time on [what you do].\n"
    "- **Before:** I got here through [the job or study that led to it].\n"
    "- **Next:** I am looking for [what you want], because [your reason].")


NOTES = """TITLE: Budget for the spring campaign
GIST: The total stays the same. A part of it moves from print to online ads.
TASK: ME | tomorrow | Call the printer and cancel the second order | 1
TASK: Mia | by Friday | Send the new split | 0
DECISION: Keep the total the same and move a part from print to online ads | 0
OPEN: Who talks to the designers? | 2"""


def pick(question: str, system: str) -> str:
    if "notes of a meeting" in system:
        return NOTES
    if "WORKED:" in system:
        people = r"team|shop|customer|yourself|proud|years|booking"
        return PEOPLE_FEEDBACK if re.search(people, question, re.IGNORECASE) else FEEDBACK
    if "one question per line" in system:
        return PEOPLE_QUESTIONS if re.search(r"shop|manager", question, re.IGNORECASE) else QUESTIONS
    if "nothing is known about them" in system:
        return PLAN
    for pattern, answer in ANSWERS.items():
        if re.search(pattern, question, re.IGNORECASE):
            return answer
    return DEFAULT


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    pace = 0.028     # seconds between words
    requests: list = []  # what was asked, for tests

    def log_message(self, *_args) -> None:
        pass

    def _key(self) -> str:
        if self.headers.get("xi-api-key"):
            return self.headers["xi-api-key"].strip()
        if self.headers.get("x-api-key"):
            return self.headers["x-api-key"].strip()
        if self.headers.get("x-goog-api-key"):
            return self.headers["x-goog-api-key"].strip()
        auth = self.headers.get("Authorization", "").strip()
        for prefix in ("Bearer ", "Token "):
            if auth.startswith(prefix):
                return auth[len(prefix):].strip()
        return auth

    def _json(self, status: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _refuse(self) -> bool:
        fault = FAULTS.get(self._key())
        if fault:
            self._json(fault[0], {"error": {"message": fault[1]}})
        return bool(fault)

    def do_GET(self) -> None:
        if self.path.startswith("/page"):  # an ordinary website, given as a server address
            page = b"<!doctype html><title>Welcome</title>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)
            return
        if self.path.startswith("/at/openrouter") and self.path.endswith("/models"):  # shown to everybody
            self._json(200, {"data": [{"id": "openrouter/free"}, {"id": "openai/gpt-6.3-astra"}, {"id": "openai/gpt-6.3-astra:batch"}]})
            return
        if self.path.startswith("/at/commandcode"):
            self._json(200, {"data": [{"id": "claude-opus-5-6", "supported_endpoints": ["/messages"]},
                                      {"id": "gpt-6.1-terra", "supported_endpoints": ["/chat/completions"]}]})
            return
        if self._refuse():
            return
        if self.path.startswith("/at/"):
            name = self.path.split("/")[2]
            self._json(200, {"data": [{"id": one} for one in COMPANY_MODELS.get(name, [])]})
        elif self.path.startswith("/v1/user"):
            self._json(200, {"subscription": {}})
        elif self.path.startswith("/v1/auth/token"):
            self._json(200, {"access_token": "mock-token"})
        elif self.path.startswith("/v2/transcript"):
            self._json(200, {"transcripts": []})
        elif self.path.startswith("/v1/models"):
            self._json(200, {"data": [{"id": "gpt-transcribe"},
                                      {"id": "voxtral-mini-transcribe-realtime-3"}]})
        elif self.path.startswith("/v1beta"):
            self._json(200, {"models": [{"name": f"models/{name}", "supportedGenerationMethods":
                                         ["generateContent"]} for name in MODELS["gemini"]]})
        else:
            kind = "groq" if self.path.startswith("/openai") else "other" \
                if self.path.startswith("/other") else "ollama"
            self._json(200, {"data": [{"id": name} for name in MODELS[kind]]})

    def _handle_stt_post(self, raw: bytes) -> bool:
        path = self.path.split("?")[0]
        if path in ("/openai/v1/audio/transcriptions", "/other/v1/audio/transcriptions"):
            Handler.requests.append({"path": self.path, "headers": dict(self.headers),
                                     "raw_len": len(raw), "key": self._key()})
            if self._refuse():
                return True
            if path == "/openai/v1/audio/transcriptions":
                if self._key() == "mock-rate-first":
                    self._json(429, {"error": {"message": "Rate limit reached"}})
                    return True
                self._json(200, {
                    "text": "What is a hash table?",
                    "segments": [{"text": "What is a hash table?",
                                  "no_speech_prob": 0.05, "avg_logprob": -0.2}],
                })
                return True
            if path == "/other/v1/audio/transcriptions":
                if b"verbose_json" in raw:
                    self._json(400, {"error": {"message": "Unsupported response_format"}})
                    return True
                self._json(200, {"text": "How does Redis work?"})
                return True
        return False

    def do_POST(self) -> None:
        raw = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        if self._handle_stt_post(raw):
            return
        body = json.loads(raw)
        Handler.requests.append({"path": self.path, "body": body, "headers": dict(self.headers)})
        if self._refuse():
            return
        claude = self.path.endswith("/messages")
        wishes = {**body, **body.get("generationConfig", {})}
        if self._key() == "mock-picky-key" and any(one in wishes for one in (*WISHES, "thinkingConfig")):
            self._json(400, {"error": {"message": "Unsupported parameter", "type": "invalid_request_error"}})
            return
        gemini = self.path.startswith("/v1beta")
        model = self.path.split("/models/")[-1].split(":")[0] if gemini else body["model"]
        if self.path.startswith("/other") and "max_tokens" in body:
            self._json(400, {"error": {"message": "Unsupported parameter: 'max_tokens'"}})
            return
        if "retired" in model:
            self._json(404, {"error": {"message": "model_not_found", "code": "model_not_found"}})
            return
        if claude:
            system, question = body.get("system", ""), body["messages"][-1]["content"][-1]["text"]
        elif gemini:
            system = body["systemInstruction"]["parts"][0]["text"]
            question = body["contents"][-1]["parts"][0]["text"]
        else:
            system = body["messages"][0]["content"]
            content = body["messages"][-1]["content"]
            question = content if isinstance(content, str) else content[0]["text"]
        text = "" if self._key() == "mock-empty-key" else pick(question, system)
        if self._key() == "mock-slow-key":
            time.sleep(6)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            if claude:
                self.wfile.write(b'event: message_start\ndata: {"type": "message_start", "message": {"content": []}}\n\nevent: ping\ndata: {"type": "ping"}\n\n')
            for count, word in enumerate(re.findall(r"\S+\s*", text)):
                if count == 4 and self._key() == "mock-break-key":
                    self.wfile.write(b'data: {"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}}\n\n')
                    return
                piece = {"candidates": [{"content": {"parts": [{"text": word}]}}]} if gemini \
                    else {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": word}} if claude \
                    else {"choices": [{"delta": {"content": word}}]}
                self.wfile.write(f"data: {json.dumps(piece, ensure_ascii=False)}\n\n".encode())
                self.wfile.flush()
                time.sleep(Handler.pace)
            if claude:
                self.wfile.write(b'data: {"type": "message_delta", "delta": {"stop_reason": "end_turn"}}\n\ndata: {"type": "message_stop"}\n\n')
            else:
                self.wfile.write(b"data: [DONE]\n\n")
        except (BrokenPipeError, ConnectionError):
            pass
        self.close_connection = True


def play_companies() -> None:
    """Count these addresses as Groq and Google, not as a server of the person's own."""
    from dash_app.engine import answers
    def away(real):
        return lambda url: real(url) and not url.endswith(("/openai/v1", "/v1beta")) and "/at/" not in url

    answers.nearby, answers.at_home = away(answers.nearby), away(answers.at_home)


def serve(port: int = 8899) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8899
    print(f"Mock provider on http://127.0.0.1:{port}")
    serve(port).serve_forever()
