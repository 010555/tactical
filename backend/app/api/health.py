"""Infrastructure health endpoints."""

from __future__ import annotations

import logging
from typing import Any, Literal

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.readiness import NotReadyError, check_database_ready

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


class LivenessData(BaseModel):
    """Liveness status payload."""

    status: Literal["ok"]


class LivenessResponse(BaseModel):
    """Successful liveness response envelope."""

    success: Literal[True]
    data: LivenessData


class ReadinessData(BaseModel):
    """Readiness status payload."""

    status: Literal["ready"]


class ReadinessResponse(BaseModel):
    """Successful readiness response envelope."""

    success: Literal[True]
    data: ReadinessData


class NotReadyErrorDetail(BaseModel):
    """Generic not-ready error detail."""

    code: Literal["NOT_READY"]
    message: str
    details: None


class NotReadyResponse(BaseModel):
    """Not-ready error response envelope."""

    success: Literal[False]
    error: NotReadyErrorDetail


def _success_envelope(data: dict[str, Any]) -> dict[str, Any]:
    return {"success": True, "data": data}


def _error_envelope(code: str, message: str) -> dict[str, Any]:
    return {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": None,
        },
    }


@router.get(
    "/health/live",
    response_model=LivenessResponse,
    response_description="Process is alive.",
)
def liveness() -> JSONResponse:
    """Report process liveness without depending on the database."""

    return JSONResponse(
        status_code=200,
        content=_success_envelope({"status": "ok"}),
    )


@router.get(
    "/health/ready",
    response_model=ReadinessResponse,
    response_description="Service is ready.",
    responses={
        503: {
            "model": NotReadyResponse,
            "description": "Service is not ready.",
        }
    },
)
def readiness(request: Request) -> JSONResponse:
    """Report readiness only when the database state is valid.

    The check is read-only and never executes migrations.
    """

    try:
        check_database_ready(request.app.state.settings)
    except NotReadyError as exc:
        logger.warning("Database readiness check failed: reason=%s", exc.reason.value)
        return JSONResponse(
            status_code=503,
            content=_error_envelope("NOT_READY", "Service is not ready."),
        )

    return JSONResponse(
        status_code=200,
        content=_success_envelope({"status": "ready"}),
    )
