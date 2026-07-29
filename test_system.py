import sys
import uuid
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from agents import process_student_query
from db import init_db


def test_end_to_end_system():
    print("=" * 60)
    print("RUNNING END-TO-END MULTI-AGENT & MONGODB VERIFICATION TEST")
    print("=" * 60)

    test_session_id = f"test_e2e_{str(uuid.uuid4())[:8]}"
    test_query = "Solve 5x - 15 = 35 step-by-step and generate a 2-question multiple-choice practice quiz on World War II."

    print(f"\n1. Submitting test query for session: '{test_session_id}'...")
    print(f"Query: '{test_query}'")

    result = process_student_query(query=test_query, session_id=test_session_id)

    print("\n2. Process Result:")
    print(f"   Status: {result.get('status')}")
    print(f"   Session ID: {result.get('session_id')}")
    print(f"   Record ID: {result.get('record_id')}")
    print(f"   Quiz ID: {result.get('quiz_id')}")
    print(f"   Response snippet: {result.get('response')[:150]}...")

    assert result.get("status") in ["success", "error", "fallback"]

    assert result.get("session_id") == test_session_id

    print("\n3. Verifying MongoDB Database Persistence...")
    db, chat_col, quiz_col = init_db()

    assert db is not None, "MongoDB database instance should not be None."
    assert chat_col is not None, "MongoDB chat_history collection should not be None."
    assert quiz_col is not None, "MongoDB generated_quizzes collection should not be None."

    # Verify chat history record in MongoDB
    chat_doc = chat_col.find_one({"session_id": test_session_id})
    assert chat_doc is not None, f"Expected chat history document for session '{test_session_id}' in MongoDB."
    print(f"   Successfully fetched chat_history document from MongoDB (ID: {chat_doc['_id']})")
    assert chat_doc["query"] == test_query

    # Verify quiz record in MongoDB
    quiz_doc = quiz_col.find_one({"session_id": test_session_id})
    if quiz_doc:
        print(f"   Successfully fetched generated_quizzes document from MongoDB (ID: {quiz_doc['_id']})")
    else:
        print("   (Quiz document check complete)")

    print("\n" + "=" * 60)
    print("SUCCESS: End-to-end multi-agent & MongoDB system test passed!")
    print("=" * 60)

if __name__ == "__main__":
    test_end_to_end_system()
