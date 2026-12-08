from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class ComponentType(str, Enum):
    ACTOR = "actor"
    FRONTEND = "frontend"
    API = "api"
    SERVICE = "service"
    DATABASE = "database"
    FILE_STORAGE = "file_storage"
    AUTH_PROVIDER = "auth_provider"
    MESSAGE_QUEUE = "message_queue"
    EXTERNAL_SERVICE = "external_service"


class Component(BaseModel):
    id: str = Field(pattern=r"^C-\d{2,}$")
    name: str = Field(min_length=1)
    type: ComponentType
    description: str = ""


class DataFlow(BaseModel):
    id: str = Field(pattern=r"^F-\d{2,}$")
    source: str
    target: str
    data: str = Field(min_length=1)
    protocol: str | None = None


class TrustBoundary(BaseModel):
    name: str = Field(min_length=1)
    component_ids: list[str] = Field(min_length=1)


class SystemModel(BaseModel):
    components: list[Component] = Field(min_length=1)
    data_flows: list[DataFlow] = Field(default_factory=list)
    trust_boundaries: list[TrustBoundary] = Field(default_factory=list)
    authentication: str | None = None

    @model_validator(mode="after")
    def check_references(self) -> "SystemModel":
        ids = [c.id for c in self.components]
        if len(ids) != len(set(ids)):
            raise ValueError("Bileşen kimlikleri benzersiz olmalı")

        known = set(ids)
        flow_ids = [f.id for f in self.data_flows]
        if len(flow_ids) != len(set(flow_ids)):
            raise ValueError("Veri akışı kimlikleri benzersiz olmalı")

        for flow in self.data_flows:
            for ref in (flow.source, flow.target):
                if ref not in known:
                    raise ValueError(f"{flow.id} bilinmeyen bileşene bağlı: {ref}")

        for boundary in self.trust_boundaries:
            for ref in boundary.component_ids:
                if ref not in known:
                    raise ValueError(f"'{boundary.name}' güven sınırı bilinmeyen bileşen içeriyor: {ref}")

        return self

    def component(self, component_id: str) -> Component | None:
        return next((c for c in self.components if c.id == component_id), None)


class ExtractionResult(BaseModel):
    status: Literal["ok", "needs_info", "off_topic"]
    questions: list[str] = Field(default_factory=list)
    system: SystemModel | None = None

    @model_validator(mode="after")
    def check_status(self) -> "ExtractionResult":
        if self.status == "ok" and self.system is None:
            raise ValueError("status 'ok' ise system alanı dolu olmalı")
        if self.status == "needs_info" and not self.questions:
            raise ValueError("status 'needs_info' ise en az bir soru yazılmalı")
        return self
