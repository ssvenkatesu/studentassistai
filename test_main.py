from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "database" in data
    print("Health check endpoint test passed!")

def test_study_endpoint():
    test_payload = {
        "session_id": "test_session_123",
        "query": "Solve the equation 2x + 6 = 14 step-by-step."
    }
    response = client.post("/api/study", json=test_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == "test_session_123"
    assert data["query"] == test_payload["query"]
    assert "response" in data
    print("Study endpoint test passed!")

def test_history_endpoint():
    session_id = "test_session_123"
    response = client.get(f"/api/history/{session_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == session_id
    assert "history" in data
    assert isinstance(data["history"], list)
    print("History endpoint test passed!")

def test_quizzes_endpoint():
    response = client.get("/api/quizzes")
    assert response.status_code == 200
    data = response.json()
    assert "quizzes" in data
    assert isinstance(data["quizzes"], list)
    print("Quizzes endpoint test passed!")

if __name__ == "__main__":
    print("Running FastAPI TestClient endpoint assertions...")
    test_health_endpoint()
    test_study_endpoint()
    test_history_endpoint()
    test_quizzes_endpoint()
    print("All API tests passed successfully!")
