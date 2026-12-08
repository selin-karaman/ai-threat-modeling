from app.pipeline.traceability import check_traceability
from app.schemas import Requirement, SecurityTest, SystemModel, Threat
from tests.conftest import profile_system


def make_threat(threat_id, component_id="C-03"):
    return Threat(
        id=threat_id, component_id=component_id, stride=["I"], title="t", description="d",
        likelihood="low", impact="low", risk="low",
    )


def make_test(test_id, requirement_id, threat_id):
    return SecurityTest(
        id=test_id, requirement_id=requirement_id, threat_id=threat_id, title="t", objective="o",
        given=["g"], when=["w"], then=["t"], risk_checked="r",
    )


def test_detects_all_issue_kinds():
    system = SystemModel.model_validate(profile_system())
    threats = [make_threat("T-01"), make_threat("T-02"), make_threat("T-03", component_id="C-99")]
    requirements = [
        Requirement(id="G-01", threat_id="T-01", text="r"),
        Requirement(id="G-02", threat_id="T-01", text="r"),
        Requirement(id="G-03", threat_id="T-77", text="r"),
    ]
    tests = [make_test("TC-01", "G-01", "T-01"), make_test("TC-02", "G-99", "T-01")]

    kinds = {(i.kind, i.ref) for i in check_traceability(system, threats, requirements, tests)}

    assert ("broken_reference", "T-03") in kinds
    assert ("broken_reference", "G-03") in kinds
    assert ("broken_reference", "TC-02") in kinds
    assert ("threat_without_requirement", "T-02") in kinds
    assert ("threat_without_test", "T-02") in kinds
    assert ("requirement_without_test", "G-02") in kinds
    assert ("threat_without_test", "T-01") not in kinds


def test_clean_chain_has_no_issues():
    system = SystemModel.model_validate(profile_system())
    threats = [make_threat("T-01")]
    requirements = [Requirement(id="G-01", threat_id="T-01", text="r")]
    tests = [make_test("TC-01", "G-01", "T-01")]
    assert check_traceability(system, threats, requirements, tests) == []
