from pathlib import Path

import anthropic
from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.export.markdown import to_markdown
from app.export.pdf import FontsNotFound, to_pdf
from app.knowledge.base import KnowledgeBase
from app.pipeline.runner import Pipeline
from app.schemas import Analysis, AnalysisListItem, AnalysisRequest
from app.storage import AnalysisStore

settings = get_settings()

app = FastAPI(
    title="AI Threat Modeling",
    description="Doğal dilde anlatılan sistemden tehdit, güvenlik gereksinimi ve test senaryosu üretir.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

_state: dict[str, object] = {}


def get_knowledge_base() -> KnowledgeBase:
    kb = _state.get("kb")
    if not isinstance(kb, KnowledgeBase) or not kb.ready:
        kb = KnowledgeBase.load(Path(settings.knowledge_base_dir))
        _state["kb"] = kb
    return kb


def get_store() -> AnalysisStore:
    store = _state.get("store")
    if not isinstance(store, AnalysisStore):
        store = AnalysisStore(settings.database_path)
        _state["store"] = store
    return store


def get_pipeline(kb: KnowledgeBase = Depends(get_knowledge_base)) -> Pipeline:
    if not kb.ready:
        raise HTTPException(
            status_code=503,
            detail="Bilgi tabanı yüklenmemiş. Önce scripts/fetch_knowledge_base.py betiğini çalıştırın.",
        )
    if settings.demo_mode:
        from app.llm.demo_client import DemoClient

        return Pipeline(DemoClient(), kb, settings.max_retries)
    if not settings.anthropic_api_key:
        raise HTTPException(
            status_code=503,
            detail="ANTHROPIC_API_KEY tanımlı değil. Anahtarı .env dosyasına ekleyin veya DEMO_MODE=true ile demo modunu açın.",
        )

    from app.llm.anthropic_client import AnthropicClient

    client = AnthropicClient(settings.anthropic_api_key, settings.model_name, settings.max_tokens)
    return Pipeline(client, kb, settings.max_retries)


def _get_or_404(store: AnalysisStore, analysis_id: int) -> Analysis:
    analysis = store.get(analysis_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analiz bulunamadı")
    return analysis


@app.get("/api/health")
def health(kb: KnowledgeBase = Depends(get_knowledge_base)) -> dict:
    return {
        "status": "ok",
        "model": "demo" if settings.demo_mode else settings.model_name,
        "demo_mode": settings.demo_mode,
        "api_key_configured": bool(settings.anthropic_api_key),
        "knowledge_base": {"cwe": len(kb.cwe), "asvs": len(kb.asvs), "ready": kb.ready},
    }


@app.post("/api/analyses", response_model=Analysis)
def create_analysis(
    request: AnalysisRequest,
    pipeline: Pipeline = Depends(get_pipeline),
    store: AnalysisStore = Depends(get_store),
) -> Analysis:
    try:
        result = pipeline.run(request.description)
    except anthropic.APIError as error:
        raise HTTPException(status_code=502, detail=api_error_message(error)) from error
    return store.save(result)


def api_error_message(error: anthropic.APIError) -> str:
    if isinstance(error, anthropic.AuthenticationError):
        return "Anthropic API anahtarı geçersiz. .env dosyasındaki ANTHROPIC_API_KEY değerini kontrol edin."
    if isinstance(error, anthropic.PermissionDeniedError):
        return "Bu API anahtarının seçilen modele erişim izni yok."
    if isinstance(error, anthropic.NotFoundError):
        return f"Model bulunamadı: {settings.model_name}. .env dosyasındaki MODEL_NAME değerini kontrol edin."
    if isinstance(error, anthropic.RateLimitError):
        return "Anthropic API istek sınırına ulaşıldı. Bir dakika bekleyip tekrar deneyin."
    if isinstance(error, anthropic.APIConnectionError):
        return "Anthropic API'ye bağlanılamadı. İnternet bağlantısını kontrol edin."
    if "credit balance" in str(error).lower():
        return "Anthropic hesabında kredi yok. console.anthropic.com üzerinden kredi yükleyin."
    return f"Anthropic API hatası: {error}"


@app.get("/api/analyses", response_model=list[AnalysisListItem])
def list_analyses(store: AnalysisStore = Depends(get_store)) -> list[AnalysisListItem]:
    return store.list()


@app.get("/api/analyses/{analysis_id}", response_model=Analysis)
def get_analysis(analysis_id: int, store: AnalysisStore = Depends(get_store)) -> Analysis:
    return _get_or_404(store, analysis_id)


@app.delete("/api/analyses/{analysis_id}", status_code=204)
def delete_analysis(analysis_id: int, store: AnalysisStore = Depends(get_store)) -> Response:
    if not store.delete(analysis_id):
        raise HTTPException(status_code=404, detail="Analiz bulunamadı")
    return Response(status_code=204)


@app.get("/api/analyses/{analysis_id}/export/markdown")
def export_markdown(analysis_id: int, store: AnalysisStore = Depends(get_store)) -> Response:
    analysis = _get_or_404(store, analysis_id)
    return Response(
        content=to_markdown(analysis),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="analiz-{analysis_id}.md"'},
    )


@app.get("/api/analyses/{analysis_id}/export/pdf")
def export_pdf(analysis_id: int, store: AnalysisStore = Depends(get_store)) -> Response:
    analysis = _get_or_404(store, analysis_id)
    try:
        content = to_pdf(analysis, settings.pdf_font_dir)
    except FontsNotFound as error:
        raise HTTPException(status_code=500, detail=str(error)) from error
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="analiz-{analysis_id}.pdf"'},
    )


@app.get("/api/analyses/{analysis_id}/export/json")
def export_json(analysis_id: int, store: AnalysisStore = Depends(get_store)) -> Response:
    analysis = _get_or_404(store, analysis_id)
    return Response(
        content=analysis.model_dump_json(indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="analiz-{analysis_id}.json"'},
    )
