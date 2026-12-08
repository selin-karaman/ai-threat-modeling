import time

from app.knowledge.base import KnowledgeBase, normalize_asvs_id
from app.knowledge.stride_rules import expected_pairs
from app.llm.client import LLMClient
from app.llm.structured import StageError, Usage, generate
from app.pipeline import prompts
from app.pipeline.summary import build_summary
from app.pipeline.traceability import check_traceability
from app.schemas import (
    AnalysisResult,
    AnalysisStatus,
    CoverageGap,
    ExtractionResult,
    NotApplicable,
    RejectedReference,
    Requirement,
    RequirementGeneration,
    RunStats,
    SecurityTest,
    SecurityTestGeneration,
    Stride,
    SystemModel,
    Threat,
    ThreatDraft,
    ThreatGeneration,
    risk_from,
)

STAGE_SYSTEM = "sistem modeli çıkarımı"
STAGE_THREATS = "tehdit üretimi"
STAGE_REQUIREMENTS = "gereksinim üretimi"
STAGE_TESTS = "test senaryosu üretimi"

OFF_TOPIC_MESSAGE = "Üzgünüm, yalnızca analiz edilen sistemin güvenlik tehditleriyle ilgili sorulara yardımcı olabiliyorum."


def _uncovered(
    pairs: list[tuple[str, Stride]],
    threats: list[ThreatDraft],
    not_applicable: list[NotApplicable],
) -> list[tuple[str, Stride]]:
    covered = {(t.component_id, s) for t in threats for s in t.stride}
    covered |= {(n.component_id, n.stride) for n in not_applicable}
    return [pair for pair in pairs if pair not in covered]


class Pipeline:
    def __init__(self, client: LLMClient, kb: KnowledgeBase, max_retries: int = 2):
        self.client = client
        self.kb = kb
        self.max_retries = max_retries

    def _generate(self, usage: Usage, stage: str, prompt: str, schema, hard=None, soft=None):
        return generate(
            self.client,
            usage,
            stage,
            prompts.SYSTEM_PROMPT,
            prompt,
            schema,
            hard_check=hard,
            soft_check=soft,
            max_retries=self.max_retries,
        )

    def run(self, description: str) -> AnalysisResult:
        started = time.monotonic()
        usage = Usage()
        result = AnalysisResult(
            status=AnalysisStatus.COMPLETED,
            description=description.strip(),
            stats=RunStats(model=self.client.model),
        )

        try:
            extraction = self._generate(usage, STAGE_SYSTEM, prompts.extraction(result.description), ExtractionResult)
            if extraction.status == "off_topic":
                result.status = AnalysisStatus.OFF_TOPIC
                result.message = OFF_TOPIC_MESSAGE
            elif extraction.status == "needs_info":
                result.status = AnalysisStatus.NEEDS_INFO
                result.questions = extraction.questions[:3]
            else:
                system = extraction.system
                result.system = system
                self._threats(system, usage, result)
                self._requirements(system, usage, result)
                self._tests(usage, result)
                result.validation.trace_issues = check_traceability(system, result.threats, result.requirements, result.tests)
                result.summary = build_summary(result)
        except StageError as exc:
            result.status = AnalysisStatus.FAILED
            result.failed_stage = exc.stage
            result.error = exc.message
        finally:
            result.stats.duration_seconds = round(time.monotonic() - started, 2)
            result.stats.input_tokens = usage.input_tokens
            result.stats.output_tokens = usage.output_tokens
            result.stats.calls = usage.calls
            result.stats.retries = usage.retries

        return result

    def _threats(self, system: SystemModel, usage: Usage, result: AnalysisResult) -> None:
        pairs = expected_pairs(system)
        known = {c.id for c in system.components}

        def references(generation: ThreatGeneration) -> list[str]:
            errors = [f"Bilinmeyen bileşen kimliği: {t.component_id}" for t in generation.threats if t.component_id not in known]
            errors += [f"not_applicable içinde bilinmeyen bileşen: {n.component_id}" for n in generation.not_applicable if n.component_id not in known]
            return errors

        def first_pass(generation: ThreatGeneration) -> list[str]:
            errors = references(generation)
            if not generation.threats:
                errors.append("En az bir tehdit üretilmeli")
            return errors

        generation = self._generate(usage, STAGE_THREATS, prompts.threats(system, pairs), ThreatGeneration, hard=first_pass)
        drafts = list(generation.threats)
        not_applicable = list(generation.not_applicable)

        missing = _uncovered(pairs, drafts, not_applicable)
        if missing:
            try:
                extra = self._generate(
                    usage,
                    STAGE_THREATS,
                    prompts.missing_threats(system, missing, [d.title for d in drafts]),
                    ThreatGeneration,
                    hard=references,
                )
                drafts += extra.threats
                not_applicable += extra.not_applicable
            except StageError:
                pass
            missing = _uncovered(pairs, drafts, not_applicable)

        order = {c.id: index for index, c in enumerate(system.components)}
        drafts.sort(key=lambda d: order[d.component_id])

        threats = []
        for index, draft in enumerate(drafts, start=1):
            threat_id = f"T-{index:02d}"
            valid = []
            for cwe in draft.cwe_ids:
                if self.kb.has_cwe(cwe):
                    valid.append(cwe)
                else:
                    result.validation.rejected_references.append(RejectedReference(source_id=threat_id, kind="cwe", value=cwe))
            threats.append(
                Threat(
                    **draft.model_dump(exclude={"cwe_ids"}),
                    cwe_ids=valid,
                    id=threat_id,
                    risk=risk_from(draft.likelihood, draft.impact),
                )
            )

        result.threats = threats
        result.validation.not_applicable = not_applicable
        result.validation.coverage_gaps = [CoverageGap(component_id=cid, stride=stride) for cid, stride in missing]

    def _requirements(self, system: SystemModel, usage: Usage, result: AnalysisResult) -> None:
        threat_ids = [t.id for t in result.threats]
        known = set(threat_ids)

        def hard(generation: RequirementGeneration) -> list[str]:
            errors = [f"Bilinmeyen tehdit kimliği: {r.threat_id}" for r in generation.requirements if r.threat_id not in known]
            covered = {r.threat_id for r in generation.requirements}
            errors += [f"{tid} için gereksinim yazılmadı" for tid in threat_ids if tid not in covered]
            return errors

        def soft(generation: RequirementGeneration) -> list[str]:
            errors = []
            for requirement in generation.requirements:
                if requirement.asvs_id and self.kb.find_asvs(requirement.asvs_id) is None:
                    errors.append(self._asvs_hint(requirement.asvs_id))
            return errors

        generation = self._generate(
            usage,
            STAGE_REQUIREMENTS,
            prompts.requirements(system, result.threats, self.kb),
            RequirementGeneration,
            hard=hard,
            soft=soft,
        )

        order = {tid: index for index, tid in enumerate(threat_ids)}
        drafts = sorted(generation.requirements, key=lambda r: order[r.threat_id])

        requirements = []
        for index, draft in enumerate(drafts, start=1):
            requirement_id = f"G-{index:02d}"
            entry = self.kb.find_asvs(draft.asvs_id) if draft.asvs_id else None
            if draft.asvs_id and entry is None:
                result.validation.rejected_references.append(
                    RejectedReference(source_id=requirement_id, kind="asvs", value=draft.asvs_id)
                )
            requirements.append(
                Requirement(
                    id=requirement_id,
                    threat_id=draft.threat_id,
                    text=draft.text,
                    asvs_id=entry.id if entry else None,
                    asvs_text=entry.text if entry else None,
                )
            )
        result.requirements = requirements

    def _asvs_hint(self, value: str) -> str:
        parts = normalize_asvs_id(value).split(".")
        section_id = ".".join(parts[:2])
        options = self.kb.asvs_in_section(section_id)[:20]
        if options:
            listing = "; ".join(f"{e.id}: {e.text[:120]}" for e in options)
            return f"{value} ASVS 5.0 listesinde yok. {section_id} bölümündeki geçerli maddeler: {listing}"
        return f"{value} ASVS 5.0 listesinde yok ve {section_id} diye bir bölüm yok. Verilen bölüm listesinden seç veya null yaz."

    def _tests(self, usage: Usage, result: AnalysisResult) -> None:
        requirement_ids = [r.id for r in result.requirements]
        known = set(requirement_ids)

        def hard(generation: SecurityTestGeneration) -> list[str]:
            errors = [f"Bilinmeyen gereksinim kimliği: {t.requirement_id}" for t in generation.test_cases if t.requirement_id not in known]
            covered = {t.requirement_id for t in generation.test_cases}
            errors += [f"{rid} için test senaryosu yazılmadı" for rid in requirement_ids if rid not in covered]
            return errors

        generation = self._generate(
            usage,
            STAGE_TESTS,
            prompts.security_tests(result.threats, result.requirements),
            SecurityTestGeneration,
            hard=hard,
        )

        threat_of = {r.id: r.threat_id for r in result.requirements}
        order = {rid: index for index, rid in enumerate(requirement_ids)}
        drafts = sorted(generation.test_cases, key=lambda t: order[t.requirement_id])
        result.tests = [
            SecurityTest(**draft.model_dump(), id=f"TC-{index:02d}", threat_id=threat_of[draft.requirement_id])
            for index, draft in enumerate(drafts, start=1)
        ]
