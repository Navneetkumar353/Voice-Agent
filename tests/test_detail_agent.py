from datetime import time
from unittest.mock import patch

import pytest

from detail_agent import (
    evaluate_customer_details,
    get_clarification_question,
    merge_customer_details,
    run_detail_agent,
)
from schemas import CustomerDetails, CustomerIntent


@pytest.mark.parametrize(
    "details, expected_question",
    [
        (
            CustomerDetails(),
            "Which appliance needs repair?",
        ),
        (
            CustomerDetails(appliance="TV"),
            "What problem are you experiencing with your appliance?",
        ),
        (
            CustomerDetails(appliance="TV", problem="Black screen"),
            "What is the nearest landmark to your address?",
        ),
        (
            CustomerDetails(
                appliance="TV",
                problem="Black screen",
                landmark="Dapodi Bridge",
            ),
            "What specific time would you prefer for the visit?",
        ),
    ],
)
def test_clarification_questions(details, expected_question):
    assert get_clarification_question(details) == expected_question


def test_merge_customer_details():
    previous = CustomerDetails(
        appliance="TV",
        landmark="Dapodi Bridge",
        preferred_time="10:00",
    )

    latest = CustomerDetails(problem="Black screen")

    result = merge_customer_details(previous, latest)

    assert result.appliance == "TV"
    assert result.problem == "Black screen"
    assert result.landmark == "Dapodi Bridge"
    assert result.preferred_time == time(10, 0)
    assert get_clarification_question(result) is None


def test_time_normalization():
    details = CustomerDetails(preferred_time="14:00:00Z")

    assert details.preferred_time == time(14, 0)
    assert details.preferred_time.tzinfo is None


@pytest.mark.parametrize(
    "details, expected_outcome",
    [
        (CustomerDetails(urgent=True), "escalate"),
        (
            CustomerDetails(intent=CustomerIntent.UNAVAILABLE),
            "clarify",
        ),
        (
            CustomerDetails(intent=CustomerIntent.CANCEL),
            "cancel",
        ),
        (
            CustomerDetails(intent=CustomerIntent.OPT_OUT),
            "opt_out",
        ),
    ],
)
def test_detail_outcomes(details, expected_outcome):
    outcome, _ = evaluate_customer_details(details)

    assert outcome == expected_outcome


def test_unresolved_details_escalate():
    with (
        patch(
            "detail_agent.can_contact_customer",
            return_value=True,
        ),
        patch(
            "detail_agent.extract_customer_details",
            return_value=CustomerDetails(),
        ) as extract_details,
        patch("detail_agent.save_detail_interaction") as save_interaction,
    ):
        _, outcome, _ = run_detail_agent(
            "V001",
            ["Unclear", "Not sure", "Maybe", "Still unsure"],
        )

        assert outcome == "escalate"
        assert extract_details.call_count == 3
        save_interaction.assert_called_once()