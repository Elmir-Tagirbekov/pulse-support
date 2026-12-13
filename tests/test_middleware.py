import uuid

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_request_id_header():

    response = client.get("/")

    assert response.status_code == 200

    request_id = response.headers.get("X-Request-ID")

    assert request_id is not None

    uuid.UUID(request_id)


def test_request_tracking_logs(caplog):

    with caplog.at_level("INFO", logger="app.core.middleware"):

        response = client.get("/health")

    assert response.status_code == 200

    assert "Request completed" in caplog.text
    assert "method=GET" in caplog.text
    assert "path=/health" in caplog.text
    assert "status_code=200" in caplog.text
    assert "request_id=" in caplog.text
    assert "process_time=" in caplog.text