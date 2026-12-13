import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

import main
from pipeline import workflow


@pytest.fixture(autouse=True)
def temp_logs(tmp_path, monkeypatch):
    monkeypatch.setattr(workflow, "LOG_DIR", tmp_path)
    monkeypatch.setattr(workflow.run, "__defaults__", (tmp_path, None))
    return tmp_path


def test_record_only_accepts_real_runs_and_actions(temp_logs):
    run_id = main.run_scenario(main.load_scenarios()["SC-04"], "mock")["run_id"]
    record = ["record", "--status", "completed", "--run-id"]
    assert main.main(record + ["nope", "--action", "handover"]) == 1
    assert main.main(record + [run_id, "--action", "listen"]) == 1
    assert not (temp_logs / "actions.jsonl").exists()
    assert main.main(record + [run_id, "--action", "handover"]) == 0


def test_llm_mode_end_to_end_against_a_local_stub():
    """Real SDK and real pipeline; only the API server is fake. No credentials or network."""
    anthropic = pytest.importorskip("anthropic")
    from providers.llm_provider import AnthropicProvider

    requests = []
    draft = {"summary": "Operator support.", "suggested_wording": "",
             "next_steps": [{"text": "Hand over to a trained human and call 112.",
                             "section_id": "3.1"}]}

    class Stub(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["content-length"])))
            requests.append((body, self.headers.get("anthropic-beta", "")))
            is_draft = "next_steps" in body["output_config"]["format"]["schema"]["properties"]
            reply = json.dumps({
                "id": "msg_stub", "type": "message", "role": "assistant", "model": body["model"],
                "content": [{"type": "text",
                             "text": json.dumps(draft if is_draft else {"indicators": []})}],
                "stop_reason": "end_turn", "stop_sequence": None,
                "usage": {"input_tokens": 1, "output_tokens": 1},
            }).encode()
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(reply)))
            self.end_headers()
            self.wfile.write(reply)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        client = anthropic.Anthropic(
            api_key="test-key", base_url=f"http://127.0.0.1:{server.server_port}", max_retries=0)
        report = workflow.run(main.load_scenarios()["SC-04"], AnthropicProvider(client=client))
    finally:
        server.shutdown()

    assert report["errors"] == [] and report["safety_findings"] == []
    assert report["category"] == "URGENT_HUMAN_REVIEW"
    assert report["draft"] == draft
    body, betas = requests[0]
    assert len(requests) == 2 and body["fallbacks"] == "default"
    assert "server-side-fallback-2026-07-01" in betas
