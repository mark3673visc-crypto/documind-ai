from app.services.demo import load_fixtures
from tests.conftest import make_pdf

CONTRACT = make_pdf(
    [
        "Section 1. The employee salary is 50,000 credits per year.\nPaid monthly.",
        "Section 2. Termination requires 30 days written notice by either party.",
    ]
)


def _upload(client, data=CONTRACT, name="contract.pdf", content_type="application/pdf"):
    return client.post("/api/documents", files={"file": (name, data, content_type)})


def test_health_reports_mode(client_factory):
    client = client_factory()
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["mode"] == "live"
    assert body["provider"] == "mock"
    assert body["uploads_enabled"] is True


def test_upload_process_chat_summary_delete(client_factory):
    client = client_factory()

    response = _upload(client)
    assert response.status_code == 202
    doc_id = response.json()["id"]

    # Background ingestion has completed by the time TestClient returns.
    status = client.get(f"/api/documents/{doc_id}").json()
    assert status["status"] == "ready"
    assert status["page_count"] == 2

    listed = client.get("/api/documents").json()["documents"]
    assert [d["id"] for d in listed] == [doc_id]

    preview = client.get(f"/api/documents/{doc_id}/file")
    assert preview.status_code == 200
    assert preview.headers["content-type"] == "application/pdf"
    assert preview.content.startswith(b"%PDF")

    chat = client.post(
        "/api/chat",
        json={"document_ids": [doc_id], "question": "What notice is required for termination?"},
    ).json()
    assert chat["insufficient_evidence"] is False
    assert chat["citations"][0]["page_number"] == 2
    assert "notice" in chat["citations"][0]["excerpt"].lower()

    summary = client.post(f"/api/documents/{doc_id}/summary", json={"length": "short"})
    assert summary.status_code == 200
    assert summary.json()["source"] == "generated"
    cached = client.post(f"/api/documents/{doc_id}/summary", json={"length": "short"}).json()
    assert cached["source"] == "cached"

    assert client.delete(f"/api/documents/{doc_id}").status_code == 204
    assert client.get(f"/api/documents/{doc_id}").status_code == 404
    gone = client.post("/api/chat", json={"document_ids": [doc_id], "question": "notice?"})
    assert gone.status_code == 404
    assert gone.json()["error"]["code"] == "not_found"


def test_duplicate_upload_returns_existing_document(client_factory):
    client = client_factory()
    first = _upload(client).json()
    second = _upload(client, name="copy.pdf")
    assert second.status_code == 200
    assert second.json()["id"] == first["id"]


def test_upload_validation_errors(client_factory):
    client = client_factory(MAX_UPLOAD_MB="1")

    wrong_type = _upload(client, data=b"hello", name="notes.txt", content_type="text/plain")
    assert wrong_type.status_code == 415

    fake_pdf = _upload(client, data=b"not really a pdf", name="fake.pdf")
    assert fake_pdf.status_code == 400
    assert fake_pdf.json()["error"]["code"] == "invalid_file"

    scanned = _upload(client, data=make_pdf([""]), name="scan.pdf")
    assert scanned.status_code == 422
    assert "OCR" in scanned.json()["error"]["message"]

    too_big = _upload(client, data=b"%PDF-" + b"0" * (1024 * 1024 + 10), name="big.pdf")
    assert too_big.status_code == 413


def test_chat_validation_and_unknown_document(client_factory):
    client = client_factory()
    assert client.post("/api/chat", json={"document_ids": [], "question": "hi"}).status_code == 422
    missing = client.post(
        "/api/chat",
        json={"document_ids": ["00000000-0000-0000-0000-000000000000"], "question": "hi"},
    )
    assert missing.status_code == 404


def test_reindex_required_when_embedding_model_changes(client_factory):
    client = client_factory()
    doc_id = _upload(client).json()["id"]
    client = client_factory(EMBEDDING_MODEL="another-model")
    response = client.post("/api/chat", json={"document_ids": [doc_id], "question": "notice?"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "reindex_required"
    assert client.post(f"/api/documents/{doc_id}/reprocess").status_code == 202
    ok = client.post("/api/chat", json={"document_ids": [doc_id], "question": "notice period?"})
    assert ok.status_code == 200


def test_daily_limit(client_factory):
    client = client_factory(DAILY_AI_REQUEST_LIMIT="1")
    doc_id = _upload(client).json()["id"]
    payload = {"document_ids": [doc_id], "question": "notice?"}
    assert client.post("/api/chat", json=payload).status_code == 200
    limited = client.post("/api/chat", json=payload)
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "daily_limit_reached"


def test_live_mode_can_load_bundled_sample(client_factory):
    client = client_factory()
    response = client.post("/api/documents/sample")
    assert response.status_code == 202
    doc = client.get(f"/api/documents/{response.json()['id']}").json()
    assert doc["is_sample"] and doc["status"] == "ready" and doc["page_count"] == 5


# ------------------------------------------------------------------ demo mode


def _demo_doc(client) -> str:
    documents = client.get("/api/documents").json()["documents"]
    assert len(documents) == 1 and documents[0]["is_sample"]
    return documents[0]["id"]


def test_demo_mode_answers_sample_questions_with_verified_citations(client_factory):
    client = client_factory(APP_MODE="demo", AI_PROVIDER="")
    assert client.get("/api/health").json()["provider"] is None
    doc_id = _demo_doc(client)

    response = client.post(
        "/api/chat",
        json={"document_ids": [doc_id], "question": "What is the termination notice period?"},
    ).json()
    assert response["mode"] == "demo"
    assert response["insufficient_evidence"] is False
    assert {c["page_number"] for c in response["citations"]} == {4}


def test_every_demo_fixture_citation_matches_the_sample_text(client_factory):
    client = client_factory(APP_MODE="demo", AI_PROVIDER="")
    doc_id = _demo_doc(client)
    for item in load_fixtures()["qa"]:
        response = client.post(
            "/api/chat", json={"document_ids": [doc_id], "question": item["question"]}
        ).json()
        assert response["answer"] == item["answer"], item["question"]
        assert len(response["citations"]) == len(item["citations"]), item["question"]
        expected_pages = [c["page"] for c in item["citations"]]
        assert [c["page_number"] for c in response["citations"]] == expected_pages


def test_demo_mode_unsupported_question_and_restrictions(client_factory):
    client = client_factory(APP_MODE="demo", AI_PROVIDER="")
    doc_id = _demo_doc(client)

    unsupported = client.post(
        "/api/chat", json={"document_ids": [doc_id], "question": "Who won the 1998 World Cup?"}
    ).json()
    assert unsupported["insufficient_evidence"] is True
    assert unsupported["citations"] == []

    assert _upload(client).status_code == 403
    assert client.delete(f"/api/documents/{doc_id}").status_code == 403

    summary = client.post(f"/api/documents/{doc_id}/summary", json={"length": "detailed"})
    assert summary.json()["source"] == "demo"
    assert client.get("/api/demo/questions").json()["questions"]


def test_cors_origins_accepts_comma_separated_env(configure):
    configure(CORS_ORIGINS="http://localhost:3000, https://example.com")
    from app.core.config import get_settings

    assert get_settings().cors_origins == ["http://localhost:3000", "https://example.com"]
