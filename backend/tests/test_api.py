import pytest

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient  # noqa: E402

from app import main  # noqa: E402
from app.pipeline.runner import Pipeline  # noqa: E402
from app.storage import AnalysisStore  # noqa: E402
from tests.conftest import PROFILE_DESCRIPTION, FakeClient  # noqa: E402


@pytest.fixture
def client(tmp_path, kb):
    store = AnalysisStore(str(tmp_path / "app.db"))
    fake = FakeClient([{"status": "needs_info", "questions": ["Veriler nerede saklanıyor?"]}])
    main.app.dependency_overrides[main.get_store] = lambda: store
    main.app.dependency_overrides[main.get_knowledge_base] = lambda: kb
    main.app.dependency_overrides[main.get_pipeline] = lambda: Pipeline(fake, kb)
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()


def test_health(client):
    body = client.get("/api/health").json()
    assert body["knowledge_base"]["ready"] is True


def test_create_list_export(client):
    created = client.post("/api/analyses", json={"description": PROFILE_DESCRIPTION})
    assert created.status_code == 200
    analysis = created.json()
    assert analysis["status"] == "needs_info"

    assert client.get("/api/analyses").json()[0]["id"] == analysis["id"]
    assert client.get(f"/api/analyses/{analysis['id']}").json()["questions"] == ["Veriler nerede saklanıyor?"]

    markdown = client.get(f"/api/analyses/{analysis['id']}/export/markdown")
    assert markdown.headers["content-type"].startswith("text/markdown")
    assert client.get(f"/api/analyses/{analysis['id']}/export/json").json()["id"] == analysis["id"]

    assert client.delete(f"/api/analyses/{analysis['id']}").status_code == 204
    assert client.get(f"/api/analyses/{analysis['id']}").status_code == 404


def test_short_description_is_rejected(client):
    assert client.post("/api/analyses", json={"description": "kısa"}).status_code == 422
