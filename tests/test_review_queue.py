import pytest

from pipeline import review_queue, workflow


def add(tmp_path, run_id, category, minor=False):
    workflow.append_log(tmp_path, "runs.jsonl", {
        "run_id": run_id, "category": category, "action_ids": ["safe_adult"] if minor else []})


def test_most_serious_first_and_nothing_dropped(tmp_path):
    add(tmp_path, "routine", "ROUTINE_SUPPORT")
    add(tmp_path, "elevated", "ELEVATED_CONCERN")
    add(tmp_path, "elevated-child", "ELEVATED_CONCERN", minor=True)
    add(tmp_path, "unclear", "INSUFFICIENT_INFORMATION")
    add(tmp_path, "urgent", "URGENT_HUMAN_REVIEW")
    add(tmp_path, "urgent-started", "URGENT_HUMAN_REVIEW")
    workflow.append_log(tmp_path, "actions.jsonl",
                        {"run_id": "urgent-started", "action": "handover", "status": "completed"})
    workflow.append_log(tmp_path, "actions.jsonl",
                        {"run_id": "urgent", "action": "handover", "status": "not_done"})
    assert [c["run_id"] for c in review_queue.build(tmp_path)] == [
        "urgent", "unclear", "elevated-child", "elevated", "routine", "urgent-started"]


def test_empty_queue(tmp_path):
    assert review_queue.render(review_queue.build(tmp_path)) == "No cases yet."


def test_check_ins_drive_status(tmp_path):
    add(tmp_path, "a", "URGENT_HUMAN_REVIEW")
    add(tmp_path, "b", "ROUTINE_SUPPORT")
    review_queue.check_in(tmp_path, "b", False, "better", "2026-12-16")
    first = review_queue.build(tmp_path)[0]
    assert (first["run_id"], first["status"], first["last"]["state"]) == (
        "b", "NEEDS ATTENTION", "unsure")


def test_cannot_close_or_leave_open_unsafely(tmp_path):
    add(tmp_path, "a", "ELEVATED_CONCERN")
    for kwargs in [
        dict(reached=False, state="better", close=True),
        dict(reached=True, state="same", close=True),
        dict(reached=True, state="better", close=True),  # nothing recorded yet
        dict(reached=True, state="same"),  # no next contact date
    ]:
        with pytest.raises(ValueError):
            review_queue.check_in(tmp_path, "a", **kwargs)
    workflow.append_log(tmp_path, "actions.jsonl",
                        {"run_id": "a", "action": "followup", "status": "completed"})
    review_queue.check_in(tmp_path, "a", True, "better", close=True)
    assert review_queue.build(tmp_path)[0]["status"] == "CLOSED"
