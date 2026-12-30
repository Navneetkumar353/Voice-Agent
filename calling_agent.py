from database import can_contact_customer, save_call_response


CALL_PROMPT = (
    "Press 1 to confirm tomorrow's visit, "
    "2 to cancel, 3 to reschedule."
)


def handle_call_response(response: str | None) -> tuple[str, str]:
    if response is None or not response.strip():
        return "no_answer", "No response received. Follow-up required."

    response = response.strip()

    if response.casefold().rstrip(".!?") in {
        "do not call me again",
        "don't call me again",
        "stop calling me",
    }:
        return (
            "opt_out",
            "Understood. We will stop automated calls to your number.",
        )    

    if response == "1":
        return "confirm", "Thank you. Let's collect your repair details."

    if response == "2":
        return "cancel", "Your cancellation request has been received."

    if response == "3":
        return "reschedule", "Please provide your preferred time slot."

    return "invalid", f"Invalid selection. {CALL_PROMPT}"


def run_calling_agent(
    visit_id: str,
    response: str | None,
) -> tuple[str, str]:
    if not can_contact_customer(visit_id):
        return "blocked", "Customer has opted out of automated calls."

    response_type, message = handle_call_response(response)

    save_call_response(visit_id, response, response_type)

    return response_type, message