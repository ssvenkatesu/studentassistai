import os
import sys
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

# Load environment variables from .env file
load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = "study_assistant_db"

def get_db_client(uri: str = MONGO_URI, timeout_ms: int = 3000) -> MongoClient:
    """Create and return a PyMongo MongoClient instance."""
    return MongoClient(uri, serverSelectionTimeoutMS=timeout_ms)

def init_db(client: MongoClient = None):
    """
    Verifies MongoDB connection and ensures database and required collections exist.
    Returns tuple (db, chat_history_col, quizzes_col).
    """
    if client is None:
        client = get_db_client()

    try:
        # Verify server connection
        client.admin.command("ping")
        print("Successfully connected to MongoDB!")
    except (ConnectionFailure, ServerSelectionTimeoutError) as e:
        print(f"Failed to connect to MongoDB at {MONGO_URI}: {e}")
        print("Note: Ensure MongoDB server is running locally or MONGO_URI in .env is correct.")
        return None, None, None

    db = client[DB_NAME]
    existing_collections = db.list_collection_names()

    # Ensure 'chat_history' collection exists
    if "chat_history" not in existing_collections:
        db.create_collection("chat_history")
        print("Created collection: 'chat_history'")
    else:
        print("Collection 'chat_history' ready.")

    # Ensure 'generated_quizzes' collection exists
    if "generated_quizzes" not in existing_collections:
        db.create_collection("generated_quizzes")
        print("Created collection: 'generated_quizzes'")
    else:
        print("Collection 'generated_quizzes' ready.")

    chat_history_col = db["chat_history"]
    quizzes_col = db["generated_quizzes"]

    return db, chat_history_col, quizzes_col

if __name__ == "__main__":
    print("Verifying MongoDB connection and initializing database...")
    db, chat_col, quiz_col = init_db()
    if db is not None:
        print(f"Database '{DB_NAME}' initialized successfully.")
    else:
        print("Database initialization check complete (MongoDB server unreachable or offline).")
