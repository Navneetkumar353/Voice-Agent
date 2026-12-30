from unittest.mock import patch

import pytest
from langchain_google_genai.chat_models import GoogleAPIError

from detail_agent import run_detail_agent
from rag import (
    UNKNOWN_ANSWER,
    answer_customer_question,
    retrieve_documents,
)
from schemas import CustomerDetails


@pytest.mark.parametrize(
    "question, expected_ids",
    [
        ("What is the inspection charge?", ["PRICE001"]),
        ("How much will the repair cost?", []),
    ],
)
def test_document_retrieval(question, expected_ids):
    documents = retrieve_documents(question)

    assert [document["id"] for document in documents] == expected_ids


def test_unknown_question():
    with patch("rag.ChatGoogleGenerativeAI") as model:
        supported, answer = answer_customer_question(
            "How much will the repair cost?"
        )

        assert supported is False
        assert answer == UNKNOWN_ANSWER
        model.assert_not_called()


@pytest.mark.parametrize("supported", [True, False])
def test_detail_agent_question_handling(supported):
    details = CustomerDetails(
        appliance="TV",
        problem="Black screen",
        landmark="Dapodi Bridge",
        preferred_time="09:00",
        customer_question="What is the inspection charge?",
    )

    answer = "INR 299" if supported else UNKNOWN_ANSWER

    with (
        patch(
            "detail_agent.can_contact_customer",
            return_value=True,
        ),
        patch(
            "detail_agent.extract_customer_details",
            return_value=details,
        ),
        patch(
            "detail_agent.answer_customer_question",
            return_value=(supported, answer),
        ),
        patch("detail_agent.save_detail_interaction"),
    ):
        _, outcome, message = run_detail_agent(
            "V001",
            ["Customer details and pricing question"],
        )

        assert outcome == ("ready" if supported else "escalate")
        assert answer in message


def test_model_failure_escalates():
    with (
        patch(
            "detail_agent.can_contact_customer",
            return_value=True,
        ),
        patch(
            "detail_agent.extract_customer_details",
            side_effect=GoogleAPIError(
            code=503,
            response_json={
                "error": {
                    "code": 503,
                    "message": "Service unavailable",
                    "status": "UNAVAILABLE",
                }
            },
        ),
        
        ),
        patch("detail_agent.save_detail_interaction") as save_interaction,
    ):
        _, outcome, message = run_detail_agent(
            "V001",
            ["My TV is broken"],
        )

        assert outcome == "escalate"
        assert "Human review" in message
        save_interaction.assert_called_once()