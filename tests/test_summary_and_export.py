import json

import main
from pipeline import summary_page, workflow
from providers.mock_provider import MockProvider
from scripts import export_transcript


def test_page_shows_headline_and_escapes_untrusted_text(tmp_path):
    case = main.load_scenarios()["SC-04"]
    report = workflow.run(case, MockProvider(), log_dir=tmp_path)
    report["draft"]["suggested_wording"] = "<script>alert(1)</script>"
    page = summary_page.build(report)
    assert "SERIOUS: get a trained person now" in page
    assert "<script>" not in page


def test_export_keeps_messages_and_removes_private_details(tmp_path):
    entries = [
        {"type": "user", "message": {"content": "<system-reminder>secret</system-reminder>hi"}},
        {"type": "attachment", "attachment": {"type": "queued_command", "prompt": "what phase"}},
        {"type": "assistant", "message": {"content": [{"type": "text", "text": "hello"}]}},
    ]
    path = tmp_path / "s.jsonl"
    path.write_text("\n".join(json.dumps(e) for e in entries), encoding="utf-8")
    text = "\n".join(export_transcript.convert(path))
    assert "hi" in text and "what phase" in text and "hello" in text and "secret" not in text
    cleaned = export_transcript.redact("C:/Users/somebody a@b.com", ["somebody"])
    assert cleaned == "C:/Users/[USER] [EMAIL REMOVED]"


def test_hand_entered_test_is_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "TEST_DIR", tmp_path / "t")
    case = main.load_scenarios()["SC-01"]
    report = workflow.run(case, MockProvider(), log_dir=tmp_path)
    main.save_test(case, report)
    saved = (tmp_path / "t" / f"run_{report['run_id']}.txt").read_text(encoding="utf-8")
    assert case["narrative"] in saved and "OPERATOR REPORT" in saved


def test_chat_view_makes_escaped_bubbles_and_folds_tools():
    from scripts import chat_view

    markdown = ("## User\n\nhi <script>x</script>\n\n## AI\n\nhello\n\n<details>\n"
                "<summary>Tool result (1 lines, click to open)</summary>\n\n~~~~text\n## User\n~~~~\n\n"
                "</details>\n")
    assert [kind for kind, _, _ in chat_view.parse(markdown)] == ["user", "ai", "tool"]
    page = chat_view.render(markdown, "t")
    assert 'class="b user"' in page and 'class="b ai"' in page and "<script>" not in page
