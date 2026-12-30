from unittest.mock import patch

import pytest

from calling_agent import handle_call_response, run_calling_agent


@pytest.mark.parametrize(
    "response, expected_type",
    [
        ("1", "confirm"),
        ("2", "cancel"),
        ("3", "reschedule"),
        ("7", "invalid"),
        (None, "no_answer"),
        ("", "no_answer"),
        ("Do not call me again", "opt_out"),
        ("STOP CALLING ME!", "opt_out"),
    ],
)
def test_handle_call_response(response, expected_type):
    response_type, message = handle_call_response(response)

    assert response_type == expected_type
    assert message


def test_call_response_is_saved():
    with patch(
        "calling_agent.can_contact_customer",
        return_value=True,
    ), patch("calling_agent.save_call_response") as save_response:
        response_type, _ = run_calling_agent("V001", "7")

        assert response_type == "invalid"
        save_response.assert_called_once_with("V001", "7", "invalid")


def test_opted_out_customer_is_blocked():
    with patch(
        "calling_agent.can_contact_customer",
        return_value=False,
    ), patch("calling_agent.save_call_response") as save_response:
        response_type, _ = run_calling_agent("V001", "1")

        assert response_type == "blocked"
        save_response.assert_not_called()