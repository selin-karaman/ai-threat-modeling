import re
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class Stride(str, Enum):
    SPOOFING = "S"
    TAMPERING = "T"
    REPUDIATION = "R"
    INFORMATION_DISCLOSURE = "I"
    DENIAL_OF_SERVICE = "D"
    ELEVATION_OF_PRIVILEGE = "E"


STRIDE_LABELS = {
    Stride.SPOOFING: "Kimlik sahteciliği (Spoofing)",
    Stride.TAMPERING: "Kurcalama (Tampering)",
    Stride.REPUDIATION: "İnkâr (Repudiation)",
    Stride.INFORMATION_DISCLOSURE: "Bilgi ifşası (Information Disclosure)",
    Stride.DENIAL_OF_SERVICE: "Hizmet engelleme (Denial of Service)",
    Stride.ELEVATION_OF_PRIVILEGE: "Yetki yükseltme (Elevation of Privilege)",
}


class Level(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


_LEVEL_SCORE = {Level.LOW: 1, Level.MEDIUM: 2, Level.HIGH: 3}
_CWE_PATTERN = re.compile(r"^CWE-\d+$")


def risk_from(likelihood: Level, impact: Level) -> RiskLevel:
    score = _LEVEL_SCORE[likelihood] + _LEVEL_SCORE[impact]
    if score == 6:
        return RiskLevel.CRITICAL
    if score == 5:
        return RiskLevel.HIGH
    if score == 4:
        return RiskLevel.MEDIUM
    return RiskLevel.LOW


class ThreatDraft(BaseModel):
    component_id: str
    stride: list[Stride] = Field(min_length=1)
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    cwe_ids: list[str] = Field(default_factory=list)
    likelihood: Level
    impact: Level

    @field_validator("cwe_ids", mode="before")
    @classmethod
    def normalize_cwe(cls, values: list) -> list[str]:
        result = []
        for value in values or []:
            text = str(value).strip().upper()
            if text.isdigit():
                text = f"CWE-{text}"
            if not _CWE_PATTERN.match(text):
                raise ValueError(f"Geçersiz CWE biçimi: {value}")
            if text not in result:
                result.append(text)
        return result


class NotApplicable(BaseModel):
    component_id: str
    stride: Stride
    reason: str = Field(min_length=1)


class ThreatGeneration(BaseModel):
    threats: list[ThreatDraft] = Field(default_factory=list)
    not_applicable: list[NotApplicable] = Field(default_factory=list)


class Threat(ThreatDraft):
    id: str = Field(pattern=r"^T-\d{2,}$")
    risk: RiskLevel
