from typing import Required, TypedDict

from calling_agent import CALL_PROMPT, run_calling_agent
from database import save_call_transcript
from langgraph.graph import END, START, StateGraph

from detail_agent import run_detail_agent
from decision_agent import run_decision_agent
from schemas import CustomerDetails


class WorkflowState(TypedDict, total=False):
    visit_id: Required[str]
    call_response: Required[str | None]
    customer_replies: Required[list[str]]

    outcome: str
    call_message: str
    detail_message: str
    transcript: list[dict[str, str]]
    details: CustomerDetails

    decision: str
    reason: str
    human_handoff: bool


def calling_node(state: WorkflowState) -> dict:
    outcome, message = run_calling_agent(
        state["visit_id"],
        state["call_response"],
    )

    if outcome != "blocked":
        save_call_transcript(
            state["visit_id"],
            CALL_PROMPT,
            state["call_response"],
            message,
            outcome,
        )

    return {
        "outcome": outcome,
        "call_message": message,
    }


def detail_node(state: WorkflowState) -> dict:
    transcript: list[dict[str, str]] = []

    details, outcome, message = run_detail_agent(
        state["visit_id"],
        state["customer_replies"],
        transcript,
    )

    return {
        "details": details,
        "outcome": outcome,
        "detail_message": message,
        "transcript": transcript,
    }


def decision_node(state: WorkflowState) -> dict:
    decision, reason = run_decision_agent(
        state["visit_id"],
        state["outcome"],
        state.get("details"),
        state.get("detail_message", state["call_message"]),
    )

    return {
        "decision": decision,
        "reason": reason,
        "human_handoff": False,
    }


def route_after_call(state: WorkflowState) -> str:
    if state["outcome"] in {"confirm", "reschedule"}:
        return "detail"

    return "decision"


def route_after_decision(state: WorkflowState) -> str:
    if state["decision"] == "escalate":
        return "human_handoff"

    return END


def human_handoff_node(state: WorkflowState) -> dict:
    return {
        "human_handoff": True,
    }


def build_workflow():
    graph = StateGraph(WorkflowState)

    graph.add_node("calling", calling_node)
    graph.add_node("detail", detail_node)
    graph.add_node("decision", decision_node)
    graph.add_node("human_handoff", human_handoff_node)

    graph.add_edge(START, "calling")

    graph.add_conditional_edges(
        "calling",
        route_after_call,
        {
            "detail": "detail",
            "decision": "decision",
        },
    )

    graph.add_edge("detail", "decision")
    graph.add_conditional_edges(
        "decision",
        route_after_decision,
        {
            "human_handoff": "human_handoff",
            END: END,
        },
    )

    graph.add_edge("human_handoff", END)

    return graph.compile()