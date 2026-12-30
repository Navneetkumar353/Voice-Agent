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