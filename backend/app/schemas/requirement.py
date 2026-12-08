from pydantic import BaseModel, Field


class RequirementDraft(BaseModel):
    threat_id: str
    asvs_id: str | None = None
    text: str = Field(min_length=1)


class RequirementGeneration(BaseModel):
    requirements: list[RequirementDraft] = Field(min_length=1)


class Requirement(RequirementDraft):
    id: str = Field(pattern=r"^G-\d{2,}$")
    asvs_text: str | None = None
