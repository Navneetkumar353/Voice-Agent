import os

import psycopg
from dotenv import load_dotenv
from pymongo import MongoClient


load_dotenv()


def get_postgres_connection():
    return psycopg.connect(
        os.environ["POSTGRES_DSN"],
        connect_timeout=5,
    )


def get_mongo_client():
    return MongoClient(
        os.environ["MONGODB_URI"],
        serverSelectionTimeoutMS=5000,
    )


def get_interactions_collection(client):
    database = client[os.environ["MONGODB_DATABASE"]]
    return database["agent_interactions"]


def save_call_response(
    visit_id: str,
    response: str | None,
    response_type: str,
) -> None:
    with get_postgres_connection() as conn:
        conn.execute(
            """
            INSERT INTO call_responses
                (visit_id, response, response_type)
            VALUES (%s, %s, %s)
            """,
            (visit_id, response, response_type),
        )

        if response_type == "opt_out":
            conn.execute(
                """
                UPDATE customers
                SET do_not_call = TRUE
                WHERE customer_id = (
                    SELECT customer_id
                    FROM visits
                    WHERE visit_id = %s
                )
                """,
                (visit_id,),
            )


def can_contact_customer(visit_id: str) -> bool:
    with get_postgres_connection() as conn:
        result = conn.execute(
            """
            SELECT c.do_not_call
            FROM customers c
            JOIN visits v ON c.customer_id = v.customer_id
            WHERE v.visit_id = %s
            """,
            (visit_id,),
        ).fetchone()

    if result is None:
        raise ValueError(f"Visit {visit_id} not found.")

    return not result[0]