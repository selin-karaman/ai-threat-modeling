import json
from pathlib import Path

import pytest

from app.knowledge.base import KnowledgeBase
from app.llm.client import LLMResponse

FIXTURES = Path(__file__).parent / "fixtures"


class FakeClient:
    model = "fake-model"

    def __init__(self, responses: list):
        self.responses = list(responses)
        self.calls: list[list[dict]] = []

    def complete(self, system: str, messages: list[dict]) -> LLMResponse:
        self.calls.append([dict(m) for m in messages])
        if not self.responses:
            raise AssertionError("Beklenenden fazla model çağrısı yapıldı")
        payload = self.responses.pop(0)
        text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
        return LLMResponse(text=text, input_tokens=100, output_tokens=50)


@pytest.fixture
def kb() -> KnowledgeBase:
    return KnowledgeBase.load(FIXTURES)


def profile_system() -> dict:
    return {
        "components": [
            {"id": "C-01", "name": "Kullanıcı", "type": "actor"},
            {"id": "C-02", "name": "React Arayüz", "type": "frontend"},
            {"id": "C-03", "name": "Node.js API", "type": "api"},
            {"id": "C-04", "name": "PostgreSQL", "type": "database"},
        ],
        "data_flows": [
            {"id": "F-01", "source": "C-01", "target": "C-02", "data": "giriş bilgileri"},
            {"id": "F-02", "source": "C-02", "target": "C-03", "data": "JWT ile profil isteği", "protocol": "HTTPS"},
            {"id": "F-03", "source": "C-03", "target": "C-04", "data": "profil sorgusu"},
        ],
        "trust_boundaries": [{"name": "tarayıcı | sunucu", "component_ids": ["C-02", "C-03"]}],
        "authentication": "JWT",
    }


PROFILE_DESCRIPTION = (
    "React arayüzü, Node.js API ve PostgreSQL kullanan bir profil uygulaması. "
    "Kullanıcılar JWT ile giriş yapıyor ve profillerini görüntülüyor."
)
