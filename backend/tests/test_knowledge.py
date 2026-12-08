from pathlib import Path

from app.knowledge.base import KnowledgeBase, normalize_asvs_id
from app.knowledge.stride_rules import STRIDE_RULES, expected_pairs
from app.schemas import ComponentType, Stride, SystemModel
from tests.conftest import profile_system


def test_cwe_list_is_loaded(kb):
    assert kb.has_cwe("CWE-639")
    assert kb.cwe["CWE-307"].name == "Improper Restriction of Excessive Authentication Attempts"
    assert not kb.has_cwe("CWE-99999")


def test_asvs_list_is_loaded(kb):
    assert kb.ready
    assert kb.find_asvs("8.2.1").text == "Test requirement B1"
    assert kb.find_asvs("V8.2.1") is not None
    assert kb.find_asvs("v5.0.0-8.2.1") is not None
    assert kb.find_asvs("16.3.1").section_id == "16.3"
    assert kb.find_asvs("8.9.9") is None


def test_asvs_sections_are_sorted_numerically(kb):
    assert [s[0] for s in kb.asvs_sections()] == ["6.3", "8.2", "16.3"]
    assert len(kb.asvs_in_section("8.2")) == 2


def test_missing_files_give_empty_base(tmp_path: Path):
    kb = KnowledgeBase.load(tmp_path)
    assert not kb.ready


def test_normalize_asvs_id():
    assert normalize_asvs_id(" V1.2.5 ") == "1.2.5"
    assert normalize_asvs_id("v5.0.0-1.2.5") == "1.2.5"


def test_every_component_type_has_rules():
    assert set(STRIDE_RULES) == set(ComponentType)


def test_expected_pairs_follow_component_types():
    pairs = expected_pairs(SystemModel.model_validate(profile_system()))
    assert ("C-01", Stride.SPOOFING) in pairs
    assert ("C-01", Stride.DENIAL_OF_SERVICE) not in pairs
    assert sum(1 for cid, _ in pairs if cid == "C-03") == 6
    assert len(pairs) == 2 + 4 + 6 + 4
