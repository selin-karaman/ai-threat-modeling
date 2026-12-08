from pydantic import BaseModel, Field

GHERKIN_KEYWORDS = (("given", "Diyelim ki"), ("when", "Eğer ki"), ("then", "O zaman"))


class SecurityTestDraft(BaseModel):
    requirement_id: str
    title: str = Field(min_length=1)
    objective: str = Field(min_length=1)
    given: list[str] = Field(min_length=1)
    when: list[str] = Field(min_length=1)
    then: list[str] = Field(min_length=1)
    risk_checked: str = Field(min_length=1)


class SecurityTestGeneration(BaseModel):
    test_cases: list[SecurityTestDraft] = Field(min_length=1)


class SecurityTest(SecurityTestDraft):
    id: str = Field(pattern=r"^TC-\d{2,}$")
    threat_id: str

    def gherkin(self) -> str:
        lines = [f"Senaryo: {self.title}"]
        for field, keyword in GHERKIN_KEYWORDS:
            for index, step in enumerate(getattr(self, field)):
                lines.append(f"  {keyword if index == 0 else 'Ve'} {step}")
        return "\n".join(lines)
