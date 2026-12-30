from datetime import time
from database import get_postgres_connection, save_decision_log
from schemas import CustomerDetails
from psycopg.errors import UniqueViolation


AVAILABLE_SLOTS = (
    time(9, 0),
    time(10, 0),
    time(11, 0),
    time(12, 0),
    time(14, 0),
    time(15, 0),
    time(16, 0),
    time(17, 0),
)


def is_valid_slot(requested_time: time) -> bool:
    return requested_time in AVAILABLE_SLOTS


def confirm_visit(visit_id: str) -> tuple[str, str]:
    with get_postgres_connection() as conn:
        result = conn.execute(
            """
            UPDATE visits
            SET status = 'confirmed'
            WHERE visit_id = %s
              AND status IN ('scheduled', 'confirmed')
              AND EXISTS (
                  SELECT 1
                  FROM final_schedule
                  WHERE final_schedule.visit_id = visits.visit_id
              )
            RETURNING visit_id
            """,
            (visit_id,),
        ).fetchone()

    if result is None:
        return "escalate", "No active appointment assignment to confirm."

    return "confirmed", "Existing appointment slot confirmed."


def cancel_visit(visit_id: str) -> tuple[str, str]:
    with get_postgres_connection() as conn:
        visit = conn.execute(
            """
            SELECT status
            FROM visits
            WHERE visit_id = %s
            FOR UPDATE
            """,
            (visit_id,),
        ).fetchone()

        if visit is None:
            return "escalate", "Appointment does not exist."

        if visit[0] == "cancelled":
            return "cancelled", "Appointment was already cancelled."

        slot = conn.execute(
            """
            DELETE FROM final_schedule
            WHERE visit_id = %s
            RETURNING technician_id, visit_date, time_slot
            """,
            (visit_id,),
        ).fetchone()

        if slot is None:
            return "escalate", "No active slot found for cancellation."

        conn.execute(
            """
            UPDATE visits
            SET status = 'cancelled'
            WHERE visit_id = %s
            """,
            (visit_id,),
        )

        waiting_customer = conn.execute(
            """
            SELECT w.customer_id
            FROM waiting_list w
            JOIN customers c ON w.customer_id = c.customer_id
            WHERE c.do_not_call = FALSE
            ORDER BY w.position
            LIMIT 1
            FOR UPDATE OF w
            """
        ).fetchone()

        if waiting_customer is None:
            return "cancelled", "Appointment cancelled and slot released."

        technician_id, visit_date, time_slot = slot
        customer_id = waiting_customer[0]
        new_visit_id = f"W-{visit_id}"

        conn.execute(
            """
            INSERT INTO visits
                (visit_id, customer_id, visit_date, status)
            VALUES (%s, %s, %s, 'scheduled')
            """,
            (new_visit_id, customer_id, visit_date),
        )

        conn.execute(
            """
            INSERT INTO final_schedule
                (visit_id, technician_id, visit_date, time_slot)
            VALUES (%s, %s, %s, %s)
            """,
            (new_visit_id, technician_id, visit_date, time_slot),
        )

        conn.execute(
            """
            DELETE FROM waiting_list
            WHERE customer_id = %s
            """,
            (customer_id,),
        )

        return (
            "cancelled",
            f"Appointment cancelled; slot allocated to {customer_id}.",
        )


def reschedule_visit(
    visit_id: str,
    requested_time: time,
) -> tuple[str, str]:
    if not is_valid_slot(requested_time):
        return "conflict", "Requested time is outside available slots."

    try:
        with get_postgres_connection() as conn:
            current_slot = conn.execute(
                """
                SELECT technician_id, visit_date, time_slot
                FROM final_schedule
                WHERE visit_id = %s
                FOR UPDATE
                """,
                (visit_id,),
            ).fetchone()

            if current_slot is None:
                return "escalate", "No active appointment found."

            technician_id, visit_date, current_time = current_slot

            if current_time == requested_time:
                conn.execute(
                    """
                    UPDATE visits
                    SET status = 'confirmed'
                    WHERE visit_id = %s
                    """,
                    (visit_id,),
                )

                return "confirmed", "Existing appointment slot confirmed."

            available_technician = conn.execute(
                """
                SELECT t.technician_id
                FROM technicians t
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM final_schedule s
                    WHERE s.technician_id = t.technician_id
                      AND s.visit_date = %s
                      AND s.time_slot = %s
                )
                ORDER BY (t.technician_id = %s) DESC,
                         t.technician_id
                LIMIT 1
                """,
                (visit_date, requested_time, technician_id),
            ).fetchone()

            if available_technician is None:
                return "conflict", "Requested slot is fully booked."

            conn.execute(
                """
                UPDATE final_schedule
                SET technician_id = %s, time_slot = %s
                WHERE visit_id = %s
                """,
                (available_technician[0], requested_time, visit_id),
            )

            conn.execute(
                """
                UPDATE visits
                SET status = 'confirmed'
                WHERE visit_id = %s
                """,
                (visit_id,),
            )

    except UniqueViolation:
        return "conflict", "Requested slot is no longer available."

    return "rescheduled", f"Appointment moved to {requested_time:%H:%M}."


def get_available_slots(visit_id: str) -> list[time]:
    with get_postgres_connection() as conn:
        visit = conn.execute(
            "SELECT visit_date FROM visits WHERE visit_id = %s",
            (visit_id,),
        ).fetchone()

        if visit is None:
            raise ValueError(f"Visit {visit_id} not found.")

        technician_count = conn.execute(
            "SELECT COUNT(*) FROM technicians"
        ).fetchone()[0]

        booked_slots = conn.execute(
            """
            SELECT time_slot, COUNT(*)
            FROM final_schedule
            WHERE visit_date = %s
              AND visit_id <> %s
            GROUP BY time_slot
            """,
            (visit[0], visit_id),
        ).fetchall()

    bookings = dict(booked_slots)

    return [
        slot
        for slot in AVAILABLE_SLOTS
        if bookings.get(slot, 0) < technician_count
    ]


def evaluate_decision(
    visit_id: str,
    outcome: str,
    details: CustomerDetails | None = None,
    reason: str = "",
) -> tuple[str, str]:
    if outcome in {"opt_out", "blocked"}:
        return "escalate", "Customer opted out; appointment requires human review."

    if outcome == "escalate":
        return "escalate", reason or "Customer requires human attention."

    if outcome in {"no_answer", "invalid"}:
        return "follow_up", "Customer response unresolved; existing slot preserved."

    if outcome == "cancel":
        return cancel_visit(visit_id)

    if outcome == "ready":
        if details is None or details.preferred_time is None:
            return "escalate", "Required scheduling details are missing."

        decision, message = reschedule_visit(
            visit_id,
            details.preferred_time,
        )

        if decision == "conflict":
            alternatives = get_available_slots(visit_id)

            available_times = ", ".join(
                slot.strftime("%H:%M") for slot in alternatives
            )

            return (
                "conflict",
                f"{message} Available alternatives: "
                f"{available_times or 'None'}.",
            )

        return decision, message

    raise ValueError(f"Unsupported outcome: {outcome}")


def run_decision_agent(
    visit_id: str,
    outcome: str,
    details: CustomerDetails | None = None,
    reason: str = "",
) -> tuple[str, str]:
    decision, message = evaluate_decision(
        visit_id,
        outcome,
        details,
        reason,
    )

    save_decision_log(visit_id, decision, message)

    return decision, message