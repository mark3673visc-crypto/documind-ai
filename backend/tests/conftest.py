import io
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

from app.core.config import get_settings
from app.db.session import reset_engine
from app.services import quota
from app.services.demo import load_fixtures


def make_pdf(pages: list[str]) -> bytes:
    """Build a small text PDF; an empty string produces a page without text."""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=LETTER)
    for text in pages:
        y = 720
        for line in text.split("\n"):
            pdf.drawString(72, y, line)
            y -= 16
        pdf.showPage()
    pdf.save()
    return buffer.getvalue()


@pytest.fixture
def configure(monkeypatch, tmp_path) -> Iterator[Callable[..., None]]:
    def _configure(**env: str) -> None:
        defaults = {
            "APP_MODE": "live",
            "AI_PROVIDER": "mock",
            "DATABASE_URL": f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
            "STORAGE_DIR": str(tmp_path / "uploads"),
            "GEMINI_API_KEY": "",
        }
        for key, value in {**defaults, **env}.items():
            monkeypatch.setenv(key, value)
        get_settings.cache_clear()
        load_fixtures.cache_clear()
        reset_engine()
        quota.reset()

    yield _configure
    reset_engine()
    get_settings.cache_clear()


@pytest.fixture
def client_factory(configure) -> Iterator[Callable[..., TestClient]]:
    clients: list[TestClient] = []

    def _make(**env: str) -> TestClient:
        configure(**env)
        from app.main import create_app

        client = TestClient(create_app())
        client.__enter__()
        clients.append(client)
        return client

    yield _make
    for client in clients:
        client.__exit__(None, None, None)
