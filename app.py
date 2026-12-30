import argparse

from calling_agent import CALL_PROMPT
from workflow import build_workflow


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Shramii Voice AI Agent simulation"
    )

    parser.add_argument("visit_id", help="Appointment identifier")

    parser.add_argument(
        "--response",
        default=None,
        help="Initial customer response",
    )

    parser.add_argument(
        "--reply",
        action="append",
        default=[],
        help="Customer follow-up reply",
    )

    args = parser.parse_args()

    result = build_workflow().invoke(
        {
            "visit_id": args.visit_id,
            "call_response": args.response,
            "customer_replies": args.reply,
        }
    )

    print(f"\nAppointment: {args.visit_id}")

    if result["outcome"] != "blocked":
        print(f"Calling Agent prompt: {CALL_PROMPT}")

    print(f"Calling Agent: {result['call_message']}")

    if "transcript" in result:
        print("\nDetail Agent conversation:")

        for turn in result["transcript"]:
            print(f"{turn['role'].title()}: {turn['content']}")

        print(result["details"].model_dump_json(indent=2))

    print(f"Decision Agent: {result['decision']}")
    print(f"Reason: {result['reason']}")
    print(f"Human handoff: {result['human_handoff']}")


if __name__ == "__main__":
    main()