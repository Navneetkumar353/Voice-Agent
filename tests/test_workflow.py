from unittest.mock import patch

import pytest

from schemas import CustomerDetails
from workflow import build_workflow


@pytest.mark.parametrize(
    "call_outcome, final_decision",
    [
        ("invalid", "follow_up"),
        ("no_answer", "follow_up"),
        ("cancel", "cancelled"),
        ("opt_out", "escalate"),
        ("blocked", "escalate"),
    ],
)
def test_direct_decision_routing(call_outcome, final_decision):
    with (
        patch(
            "workflow.run_calling_agent",
            return_value=(call_outcome, "Call processed"),
        ),
        patch("workflow.run_detail_agent") as detail,
        patch(
            "workflow.run_decision_agent",
            return_value=(final_decision, "Decision recorded"),
        ),
        patch("workflow.save_call_transcript") as save_transcript,
    ):
        result = build_workflow().invoke(
            {
                "visit_id": "V001",
                "call_response": None,
                "customer_replies": [],
            }
        )

        assert result["decision"] == final_decision
        assert result["human_handoff"] == (final_decision == "escalate")
        detail.assert_not_called()

        if call_outcome == "blocked":
            save_transcript.assert_not_called()


@pytest.mark.parametrize("call_outcome", ["confirm", "reschedule"])
def test_detail_agent_routing(call_outcome):
    details = CustomerDetails(
        appliance="TV",
        problem="Black screen",
        landmark="Dapodi Bridge",
        preferred_time="10:00",
    )

    with (
        patch(
            "workflow.run_calling_agent",
            return_value=(call_outcome, "Call processed"),
        ),
        patch(
            "workflow.run_detail_agent",
            return_value=(details, "ready", "Details collected"),
        ) as detail,
        patch(
            "workflow.run_decision_agent",
            return_value=("confirmed", "Appointment confirmed"),
        ),
        patch("workflow.save_call_transcript"),
    ):
        result = build_workflow().invoke(
            {
                "visit_id": "V001",
                "call_response": "1",
                "customer_replies": ["TV screen is black"],
            }
        )

        assert result["decision"] == "confirmed"
        assert result["details"] == details
        assert result["human_handoff"] is False

        detail.assert_called_once()


def test_urgent_case_routes_to_human():
    with (
        patch(
            "workflow.run_calling_agent",
            return_value=("confirm", "Confirmed"),
        ),
        patch(
            "workflow.run_detail_agent",
            return_value=(
                CustomerDetails(urgent=True),
                "escalate",
                "Urgent problem",
            ),
        ),
        patch(
            "workflow.run_decision_agent",
            return_value=("escalate", "Urgent problem"),
        ),
        patch("workflow.save_call_transcript"),
    ):
        result = build_workflow().invoke(
            {
                "visit_id": "V001",
                "call_response": "1",
                "customer_replies": ["Burning smell"],
            }
        )

        assert result["decision"] == "escalate"
        assert result["human_handoff"] is True
        assert result["reason"] == "Urgent problem"