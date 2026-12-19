"""Local-only Open WebUI delivery check for the adjacent example. No inference."""
import argparse
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SKILL_ID = "pilot-release-review"
MODEL = "Local delivery probe"
MAX_BYTES = 1024 * 1024


def decode(text):
    try:
        value = json.loads(text)
    except (ValueError, TypeError, RecursionError):
        return {}
    return value if isinstance(value, dict) else {}


def normalize(text):
    return text.replace("\r\n", "\n").strip() if isinstance(text, str) else ""


def inspect_delivery(messages, skill_text):
    """Check a single request, including any earlier turns replayed in it."""
    listed = full = False
    pending = {}
    expected = normalize(skill_text)
    for msg in messages if isinstance(messages, list) else []:
        if not isinstance(msg, dict):
            continue
        role = msg.get("role")
        content = normalize(msg.get("content"))
        if role == "system" and expected and expected in content:
            full = True
        elif role == "assistant" and isinstance(msg.get("tool_calls"), list):
            for call in msg["tool_calls"]:
                if not isinstance(call, dict) or not isinstance(call.get("id"), str):
                    continue
                fn = call.get("function")
                if call["id"] and isinstance(fn, dict):
                    pending[call["id"]] = fn
        elif role == "tool" and isinstance(msg.get("tool_call_id"), str):
            fn = pending.pop(msg["tool_call_id"], {})
            if fn.get("name") == "list_available_skills":
                if (content.startswith("<available_skills>") and
                        f"<id>{SKILL_ID}</id>" in content and
                        content.endswith("</available_skills>")):
                    listed = True
            elif fn.get("name") == "view_skill":
                args = decode(fn.get("arguments"))
                result = decode(content)
                if (expected and args.get("id") == result.get("id") == SKILL_ID and
                        normalize(result.get("content")) == expected):
                    full = True
    return listed, full


class Probe(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        pass  # Do not log request paths or content.

    def reply(self, data, status=200, stream=False):
        text = json.dumps(data)
        if stream:
            text = f"data: {text}\n\ndata: [DONE]\n\n"
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/event-stream" if stream else "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.rstrip("/") != "/v1/models":
            return self.reply({}, 404)
        model = dict(id=MODEL, object="model", created=1, owned_by="local")
        self.reply({"object": "list", "data": [model]})

    def do_POST(self):
        if self.path != "/v1/chat/completions":
            return self.reply({}, 404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self.reply({}, 400)
        if not 0 < size <= MAX_BYTES:
            return self.reply({}, 413)
        payload = decode(self.rfile.read(size))
        if not isinstance(payload.get("messages"), list):
            return self.reply({}, 400)
        listed, full = inspect_delivery(payload["messages"], self.server.skill_text)
        result = (f"Catalog entry: {'yes' if listed else 'no'}. "
                  f"Full skill text: {'yes' if full else 'no'}.")
        stream = payload.get("stream") is True
        choice = {"index": 0, "finish_reason": "stop",
                  "delta" if stream else "message": {"role": "assistant", "content": result}}
        self.reply({"id": "local-probe", "model": MODEL, "created": int(time.time()),
                    "object": "chat.completion.chunk" if stream else "chat.completion",
                    "choices": [choice]}, stream=stream)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0, help="default: choose a free port")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Probe) as server:
        server.skill_text = Path(__file__).with_name(SKILL_ID + ".md").read_text(encoding="utf-8")
        print(f"http://127.0.0.1:{server.server_port}/v1", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
