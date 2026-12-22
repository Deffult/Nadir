"""Nadir API.

Stateless by design: no accounts, no database, no cookies, and the server does
not log answers. The audit trail lives in the browser that produced it.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.evaluator import audit_record, catalog, triage  # noqa: E402
from engine.labs.explain import LAB_VERSION, explain_report  # noqa: E402
from engine import review as review_store  # noqa: E402
from engine.labs.parse import ocr_available, parse_report, text_from_base64  # noqa: E402
from engine.rules import ENGINE_VERSION, RULES_VERSION  # noqa: E402
from engine.schema import AnswerError  # noqa: E402

STATIC = ROOT / "app" / "static"

app = FastAPI(
    title="Nadir",
    version=RULES_VERSION,
    description=(
        "A two-action triage aid for people receiving chemotherapy. It returns "
        "'emergency now' or 'contact your oncology team today' and never clears anyone."
    ),
)


class ReviewRequest(BaseModel):
    rule_id: str
    status: str = Field(..., description="accept, edit or reject")
    reviewer: str
    note: str = ""


class LabsTextRequest(BaseModel):
    text: str = Field(..., description="The text of a lab report, pasted or from a text layer")
    lang: str = "en"


class LabsFileRequest(BaseModel):
    filename: str
    data_base64: str = Field(..., description="Base64 (data URL accepted) of a photo or PDF")
    lang: str = "en"


class TriageRequest(BaseModel):
    answers: Dict[str, Any] = Field(..., description="The eight symptom answers")
    context: Optional[Dict[str, Any]] = None
    lang: str = "en"


@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "app": "nadir",
        "rules_version": RULES_VERSION,
        "engine_version": ENGINE_VERSION,
    }


@app.get("/api/catalog")
def get_catalog() -> Dict[str, Any]:
    return catalog()


@app.post("/api/triage")
def post_triage(req: TriageRequest):
    try:
        result = triage(req.answers, req.context, lang=req.lang)
    except AnswerError as exc:
        return JSONResponse(status_code=422, content={"detail": str(exc)})
    result["audit_record"] = audit_record(result)
    result["source"] = "server"
    return JSONResponse(
        content=result,
        headers={"Cache-Control": "no-store"},
    )


@app.get("/api/review")
def get_review() -> Dict[str, Any]:
    data = review_store.load()
    return {
        "decisions": data.get("decisions", {}),
        "summary": review_store.summary(data),
    }


@app.post("/api/review")
def post_review(req: ReviewRequest):
    try:
        decision = review_store.record(req.rule_id, req.status, req.reviewer, req.note)
    except KeyError:
        return JSONResponse(status_code=404, content={"detail": f"unknown rule: {req.rule_id}"})
    except AnswerError as exc:
        return JSONResponse(status_code=422, content={"detail": str(exc)})
    return {"rule_id": req.rule_id, "decision": decision, "summary": review_store.summary()}


@app.get("/api/labs/status")
def labs_status() -> Dict[str, Any]:
    return {
        "status": "ok",
        "lab_version": LAB_VERSION,
        "ocr_available": ocr_available(),
        "accepts": ["image/png", "image/jpeg", "application/pdf", "text"],
    }


@app.post("/api/labs/text")
def post_labs_text(req: LabsTextRequest):
    if not req.text.strip():
        return JSONResponse(status_code=422, content={"detail": "text is empty"})
    parsed = parse_report(req.text)
    result = explain_report(parsed, {"kind": "pasted_text", "engine": "parser", "chars": len(req.text)})
    result["source"]["lang"] = req.lang
    return JSONResponse(content=result, headers={"Cache-Control": "no-store"})


@app.post("/api/labs/parse")
def post_labs_parse(req: LabsFileRequest):
    try:
        extracted = text_from_base64(req.filename, req.data_base64)
    except Exception as exc:  # noqa: BLE001 - report the failure, never guess
        return JSONResponse(status_code=422, content={"detail": f"could not read the file: {exc}"})

    if not extracted["text"].strip():
        return JSONResponse(
            status_code=422,
            content={
                "detail": "no readable text in this file",
                "kind": extracted["kind"],
                "engine": extracted["engine"],
                "hint": "Photograph the report straight on, in good light, or paste the text instead.",
            },
        )

    parsed = parse_report(extracted["text"])
    source = {
        "kind": extracted["kind"],
        "engine": extracted["engine"],
        "chars": len(extracted["text"]),
        "lang": req.lang,
    }
    result = explain_report(parsed, source)
    return JSONResponse(content=result, headers={"Cache-Control": "no-store"})


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/sw.js")
def service_worker() -> FileResponse:
    return FileResponse(STATIC / "sw.js", media_type="application/javascript")


@app.get("/manifest.webmanifest")
def manifest() -> FileResponse:
    return FileResponse(STATIC / "manifest.webmanifest", media_type="application/manifest+json")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
