"""Synthetic checks for the example. Run with python3 -B -m unittest test_open_webui."""
import http.client
import importlib.util
import json
from pathlib import Path
from threading import Thread
import unittest

EXAMPLE = Path(__file__).parent / "examples" / "open-webui"
SPEC = importlib.util.spec_from_file_location("probe", EXAMPLE / "probe.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
TEXT = (EXAMPLE / "pilot-release-review.md").read_text(encoding="utf-8")
SKILL = "pilot-release-review"


def exchange(name, result, skill=SKILL):
    fn = {"name": name, "arguments": json.dumps({"id": skill})}
    call = {"id": "a", "function": fn, "type": "function"}
    return [{"role": "assistant", "tool_calls": [call]},
            {"role": "tool", "tool_call_id": "a", "content": result}]


def view(body=TEXT, skill=SKILL):
    return exchange("view_skill", json.dumps({"id": skill, "content": body}))


CATALOG = exchange("list_available_skills", (
    "<available_skills>\n<skill>\n<id>pilot-release-review</id>\n</skill>\n</available_skills>"
))


class DeliveryTest(unittest.TestCase):
    def test_discovery_and_replay(self):
        self.assertEqual(probe.inspect_delivery(CATALOG, TEXT), (True, False))
        follow = [{"role": "user", "content": "Change only the count."}]
        self.assertEqual(probe.inspect_delivery(CATALOG + view() + follow, TEXT), (True, True))

    def test_user_and_assistant_cannot_supply_the_evidence(self):
        for role in ("user", "assistant"):
            msgs = [{"role": role, "content": TEXT + CATALOG[1]["content"]}]
            self.assertEqual(probe.inspect_delivery(msgs, TEXT), (False, False))

    def test_partial_mismatched_or_missing_tool_result(self):
        mismatch = view()
        mismatch[1]["tool_call_id"] = "b"
        wrong_call = view()
        wrong_call[0]["tool_calls"][0]["function"]["arguments"] = '{"id":"other"}'
        for messages in (None, [None], view(TEXT[:-30]), view(skill="other"), mismatch,
                         wrong_call, view()[1:], exchange("view_skill", "not json"),
                         exchange("other", view()[1]["content"]), CATALOG[1:]):
            self.assertEqual(probe.inspect_delivery(messages, TEXT), (False, False))

    def test_full_text_in_system_message(self):
        messages = [{"role": "system", "content": f"<skill>{TEXT}</skill>"}]
        self.assertEqual(probe.inspect_delivery(messages, TEXT), (False, True))

    def test_http_response_is_only_the_verdict(self):
        with probe.ThreadingHTTPServer(("127.0.0.1", 0), probe.Probe) as server:
            server.skill_text = TEXT
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                def send(method, path, body=None):
                    client = http.client.HTTPConnection(*server.server_address, timeout=3)
                    try:
                        client.request(method, path, body)
                        response = client.getresponse()
                        return response.status, response.read().decode()
                    finally:
                        client.close()

                self.assertEqual(json.loads(send("GET", "/v1/models")[1])["data"][0]["id"], probe.MODEL)
                path = "/v1/chat/completions"
                self.assertEqual(send("POST", path, "{broken"), (400, "{}"))
                for stream in (False, True):
                    messages = CATALOG + view() + [{"role": "user", "content": "keep this private"}]
                    status, data = send("POST", path, json.dumps(dict(messages=messages, stream=stream)))
                    self.assertEqual(status, 200)
                    self.assertNotIn("keep this private", data)
                    if stream:
                        self.assertTrue(data.endswith("data: [DONE]\n\n"))
                        data = data.splitlines()[0].removeprefix("data: ")
                    choice = json.loads(data)["choices"][0]
                    answer = choice["delta" if stream else "message"]["content"]
                    self.assertEqual(answer, "Catalog entry: yes. Full skill text: yes.")
            finally:
                server.shutdown()
                thread.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
