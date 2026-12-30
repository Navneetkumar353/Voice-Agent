import json
from pathlib import Path

from database import get_postgres_connection
from schemas import Customer, Technician, Visit


DATA_PATH = Path(__file__).parent / "data" / "mock_data.json"


def seed_database():
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    customers = [Customer.model_validate(item) for item in data["customers"]]
    technicians = [Technician.model_validate(item) for item in data["technicians"]]
    visits = [Visit.model_validate(item) for item in data["visits"]]

    with get_postgres_connection() as conn:
        with conn.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO customers (customer_id, name, do_not_call)
                VALUES (%s, %s, %s)
                ON CONFLICT (customer_id) DO NOTHING
                """,
                [
                    (customer.customer_id, customer.name, customer.do_not_call)
                    for customer in customers
                ],
            )

            cursor.executemany(
                """
                INSERT INTO technicians (technician_id, name)
                VALUES (%s, %s)
                ON CONFLICT (technician_id) DO NOTHING
                """,
                [
                    (technician.technician_id, technician.name)
                    for technician in technicians
                ],
            )

            for visit in visits:
                cursor.execute(
                    """
                    INSERT INTO visits
                        (visit_id, customer_id, visit_date, status)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (visit_id) DO NOTHING
                    RETURNING visit_id
                    """,
                    (
                        visit.visit_id,
                        visit.customer_id,
                        visit.visit_date,
                        visit.status.value,
                    ),
                )

                if cursor.fetchone():
                    cursor.execute(
                        """
                        INSERT INTO final_schedule
                            (visit_id, technician_id, visit_date, time_slot)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (
                            visit.visit_id,
                            visit.technician_id,
                            visit.visit_date,
                            visit.time_slot,
                        ),
                    )

            cursor.executemany(
                """
                INSERT INTO waiting_list (customer_id, position)
                SELECT %s, %s
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM visits
                    WHERE customer_id = %s
                )
                ON CONFLICT (customer_id) DO NOTHING
                """,
                [
                    (item["customer_id"], item["position"], item["customer_id"])
                    for item in data["waiting_list"]
                ],
            )

    print("PostgreSQL mock data initialized successfully.")


if __name__ == "__main__":
    seed_database()