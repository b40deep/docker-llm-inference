"""FastAPI application with password-gated, non-streaming inference."""
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .auth import create_session, require_authenticated_request, verify_password
from .config import Settings, get_active_model, get_settings, set_active_model
from .llm_proxy import UpstreamInferenceError, infer

STATIC_DIR = Path(__file__).parent / "static"

AVAILABLE_MODELS = ["gpt-5.6-terra", "gpt-6-astra", "DeepSeek-V4-Pro", "gpt-5.5"]

app = FastAPI(title="LLM Inference Proxy", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class LoginRequest(BaseModel):
    password: str = Field(min_length=1, max_length=1024)


class ModelSelectRequest(BaseModel):
    model: str = Field(min_length=1, max_length=256)


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=20_000)


class InferenceRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=20_000)
    history: list[HistoryMessage] = Field(default_factory=list, max_length=20)
    model: str = Field(default="", max_length=256)


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
    messages = {401: "Authentication is required.", 422: "The request is invalid."}
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": str(exc.status_code), "message": messages.get(exc.status_code, "Request failed."), "details": None}},
    )


@app.get("/", include_in_schema=False)
async def serve_login() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/workspace", include_in_schema=False)
async def serve_workspace() -> FileResponse:
    return FileResponse(STATIC_DIR / "workspace.html")


@app.get("/api/health")
async def health(settings: Settings = Depends(get_settings)) -> dict:
    return {"status": "ok", "services": {"inference": "configured" if settings.upstream_configured else "demo"}}


@app.post("/api/auth/login")
async def login(payload: LoginRequest, settings: Settings = Depends(get_settings)) -> dict:
    if not verify_password(payload.password, settings):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    session = create_session(settings)
    return {"authenticated": True, "token": session.token, "expiresAt": session.expires_at}


@app.get("/api/auth/session")
async def validate_session(_: object = Depends(require_authenticated_request)) -> dict:
    """Confirm that a browser-held session is still valid on this server."""
    return {"authenticated": True}


@app.get("/api/models")
async def list_models(
    _: object = Depends(require_authenticated_request),
) -> dict:
    """Return available models and the current active model."""
    return {"models": AVAILABLE_MODELS, "active": get_active_model()}


@app.post("/api/models/select")
async def select_model(
    payload: ModelSelectRequest,
    _: object = Depends(require_authenticated_request),
) -> dict:
    """Set the active model for inference."""
    if payload.model not in AVAILABLE_MODELS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unknown model. Available: {', '.join(AVAILABLE_MODELS)}",
        )
    set_active_model(payload.model)
    return {"active": payload.model}


@app.post("/api/inference")
async def inference(
    payload: InferenceRequest,
    _: object = Depends(require_authenticated_request),
    settings: Settings = Depends(get_settings),
) -> dict:
    try:
        if payload.model and payload.model in AVAILABLE_MODELS:
            set_active_model(payload.model)
        history = [{"role": item.role, "content": item.content} for item in payload.history]
        return {"response": await infer(payload.prompt, settings, history)}
    except UpstreamInferenceError as error:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY) from error
