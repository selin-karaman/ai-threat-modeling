import csv
import re
from dataclasses import dataclass
from pathlib import Path

CWE_FILE = "cwe.csv"
ASVS_FILE = "asvs.csv"

_ASVS_ID = re.compile(r"^\d+\.\d+\.\d+$")


@dataclass(frozen=True)
class CweEntry:
    id: str
    name: str


@dataclass(frozen=True)
class AsvsEntry:
    id: str
    text: str
    level: str
    chapter: str
    section_id: str
    section: str


def _pick(row: dict, *names: str) -> str:
    lowered = {k.strip().lower(): v for k, v in row.items() if k}
    for name in names:
        value = lowered.get(name)
        if value:
            return value.strip()
    return ""


def normalize_asvs_id(value: str) -> str:
    text = value.strip()
    text = re.sub(r"^v?\d+\.\d+\.\d+-", "", text, flags=re.IGNORECASE)
    return text.lstrip("vV")


class KnowledgeBase:
    def __init__(self, cwe: dict[str, CweEntry], asvs: dict[str, AsvsEntry]):
        self.cwe = cwe
        self.asvs = asvs

    @classmethod
    def load(cls, directory: Path) -> "KnowledgeBase":
        return cls(cls._load_cwe(directory / CWE_FILE), cls._load_asvs(directory / ASVS_FILE))

    @staticmethod
    def _load_cwe(path: Path) -> dict[str, CweEntry]:
        if not path.exists():
            return {}
        entries = {}
        with path.open(encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                raw = _pick(row, "cwe-id", "cwe_id", "id")
                name = _pick(row, "name")
                number = raw.upper().removeprefix("CWE-")
                if number.isdigit() and name:
                    entries[f"CWE-{number}"] = CweEntry(f"CWE-{number}", name)
        return entries

    @staticmethod
    def _load_asvs(path: Path) -> dict[str, AsvsEntry]:
        if not path.exists():
            return {}
        entries = {}
        with path.open(encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                req_id = normalize_asvs_id(_pick(row, "req_id", "requirement_id", "id", "#"))
                text = _pick(row, "req_description", "description", "requirement")
                if not _ASVS_ID.match(req_id) or not text:
                    continue
                section_id = normalize_asvs_id(_pick(row, "section_id")) or req_id.rsplit(".", 1)[0]
                entries[req_id] = AsvsEntry(
                    id=req_id,
                    text=text,
                    level=_pick(row, "l", "level"),
                    chapter=_pick(row, "chapter_name", "chapter"),
                    section_id=section_id,
                    section=_pick(row, "section_name", "section"),
                )
        return entries

    @property
    def ready(self) -> bool:
        return bool(self.cwe) and bool(self.asvs)

    def has_cwe(self, cwe_id: str) -> bool:
        return cwe_id in self.cwe

    def find_asvs(self, value: str) -> AsvsEntry | None:
        return self.asvs.get(normalize_asvs_id(value))

    def asvs_sections(self) -> list[tuple[str, str, str]]:
        seen: dict[str, tuple[str, str, str]] = {}
        for entry in self.asvs.values():
            seen.setdefault(entry.section_id, (entry.section_id, entry.chapter, entry.section))
        return sorted(seen.values(), key=lambda item: [int(p) for p in item[0].split(".")])

    def asvs_in_section(self, section_id: str) -> list[AsvsEntry]:
        return [e for e in self.asvs.values() if e.section_id == section_id]
