import json

from omnigent.host import smart_routing_entry
from omnigent.host.frames import (
    HostSmartRoutingEligibilityResultFrame,
    HostSmartRoutingFeedbackFrame,
    HostSmartRoutingFeedbackResultFrame,
    SmartRoutingFeedbackSession,
    decode_host_frame,
    encode_host_frame,
)
from omnigent.host.smart_routing_feedback import _result_from_answer


def test_smart_routing_entry_reads_only_user_config(monkeypatch) -> None:
    monkeypatch.setattr(
        smart_routing_entry,
        "load_global_config",
        lambda: {
            "harness": {
                "codex-native": {
                    "smart_routing": {
                        "eligible": True,
                        "feedback_command": ["save-feedback", "--json"],
                    }
                },
                "claude-native": {"smart_routing": {"eligible": "true"}},
            }
        },
    )

    assert smart_routing_entry.is_smart_routing_eligible("codex-native") is True
    assert smart_routing_entry.smart_routing_feedback_command("codex-native") == [
        "save-feedback",
        "--json",
    ]
    assert smart_routing_entry.is_smart_routing_eligible("claude-native") is False
    assert smart_routing_entry.smart_routing_feedback_command("missing") is None


def test_smart_routing_frame_round_trips_feedback_session() -> None:
    frame = HostSmartRoutingFeedbackFrame(
        request_id="req-1",
        harness="codex-native",
        feedback_id="fb-1",
        message="please route this",
        trigger="answer",
        session=SmartRoutingFeedbackSession(
            native_session_id="thread-1",
            smart_routing_state="on",
            codex_bridge_id="bridge-1",
        ),
    )

    decoded = decode_host_frame(encode_host_frame(frame))

    assert decoded == frame


def test_smart_routing_result_frames_round_trip() -> None:
    eligible = HostSmartRoutingEligibilityResultFrame("req-eligible", eligible=True)
    saved = HostSmartRoutingFeedbackResultFrame("req-feedback", feedback_id="fb-1", status="saved")
    failed = HostSmartRoutingFeedbackResultFrame("req-feedback", error="bad_reply")

    assert decode_host_frame(encode_host_frame(eligible)) == eligible
    assert decode_host_frame(encode_host_frame(saved)) == saved
    assert decode_host_frame(encode_host_frame(failed)) == failed


def test_smart_routing_feedback_accepts_only_matching_saved_answer() -> None:
    frame = HostSmartRoutingFeedbackFrame(
        request_id="req-1",
        harness="codex-native",
        feedback_id="fb-1",
        message="please route this",
        trigger="answer",
        session=None,
    )

    saved = _result_from_answer(frame, json.dumps({"feedback_id": "fb-1", "status": "saved"}))
    mismatched = _result_from_answer(
        frame, json.dumps({"feedback_id": "other", "status": "saved"})
    )
    feedback_off = _result_from_answer(
        frame, json.dumps({"feedback_id": None, "status": "feedback_off"})
    )

    assert saved == HostSmartRoutingFeedbackResultFrame(
        "req-1", feedback_id="fb-1", status="saved"
    )
    assert mismatched == HostSmartRoutingFeedbackResultFrame("req-1", error="bad_reply")
    assert feedback_off == HostSmartRoutingFeedbackResultFrame(
        "req-1", feedback_id=None, status="feedback_off"
    )
