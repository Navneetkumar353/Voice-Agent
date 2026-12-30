from datetime import time
from unittest.mock import patch

import pytest

from decision_agent import (
    is_valid_slot,
    run_decision_agent,
)
from schemas import CustomerDetails


@pytest.mark.parametrize(
    "requested_time, expected",
    [
        (time(9, 0), True),
        (time(13, 0), False),
        (time(10, 30), False),
    ],
)
def test_valid_slot(requested_time, expected):
    assert is_valid_slot(requested_time) == expected


def test_conflict_suggests_alternatives():
    with (
        patch(
            "decision_agent.reschedule_visit",
            return_value=("conflict", "Requested slot is fully booked."),
        ),
        patch(
            "decision_agent.get_available_slots",
            return_value=[time(14, 0), time(15, 0)],
        ),
        patch("decision_agent.save_decision_log"),
    ):
        decision, reason = run_decision_agent(
            "V003",
            "ready",
            CustomerDetails(preferred_time="09:00"),
        )

        assert decision == "conflict"
        assert "14:00" in reason
        assert "15:00" in reason


def test_cancellation_routing():
    with (
        patch(
            "decision_agent.cancel_visit",
            return_value=("cancelled", "Appointment cancelled."),
        ) as cancel,
        patch("decision_agent.save_decision_log"),
    ):
        decision, _ = run_decision_agent("V001", "cancel")

        assert decision == "cancelled"
        cancel.assert_called_once_with("V001")


@pytest.mark.parametrize("outcome", ["no_answer", "invalid"])
def test_unresolved_response_preserves_appointment(outcome):
    with (
        patch("decision_agent.cancel_visit") as cancel,
        patch("decision_agent.reschedule_visit") as reschedule,
        patch("decision_agent.save_decision_log"),
    ):
        decision, _ = run_decision_agent("V001", outcome)

        assert decision == "follow_up"
        cancel.assert_not_called()
        reschedule.assert_not_called()


def test_human_escalation_is_logged():
    with patch("decision_agent.save_decision_log") as save_log:
        decision, reason = run_decision_agent(
            "V006",
            "escalate",
            reason="Burning smell reported",
        )

        assert decision == "escalate"
        assert reason == "Burning smell reported"

        save_log.assert_called_once_with(
            "V006",
            "escalate",
            "Burning smell reported",
        )