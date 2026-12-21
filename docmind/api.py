"""Loopback HTTP interface to the same read-only question flow as the CLI."""

from http.client import HTTPException as HTTPClientError
from typing import Literal

import psycopg
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi_swagger import patch_fastapi
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from docmind.answer import GenerationError, ask
from docmind.ingest import connect
from docmind.search import SearchError

Source = Literal["sample", "obsidian"]


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    question: str = Field(
        min_length=1,
        max_length=1000,
        examples=["Quantas chamadas posso fazer por minuto?"],
    )
    source: Source = Field(
        default="sample", description="Use sample guides or previously selected notes."
    )


class Evidence(BaseModel):
    path: str = Field(description="Relative to the selected source.")
    index: int = Field(description="Zero-based chunk number.")
    heading: str
    quote: str


class AskResponse(BaseModel):
    source: Source
    answer: str
    abstained: bool
    citations: list[Evidence]


class ErrorResponse(BaseModel):
    detail: str


app = FastAPI(
    title="DocMind",
    docs_url=None,
    redoc_url=None,
    swagger_ui_oauth2_redirect_url=None,
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
patch_fastapi(app, swagger_ui_parameters={"validatorUrl": None})


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError):
    # The default validation response can echo private questions and unknown fields.
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Provide a question of 1 to 1000 characters and optionally "
            "a source of sample or obsidian. No other fields are allowed."
        },
    )


@app.post(
    "/ask",
    summary="Ask about indexed documentation",
    responses={
        409: {"model": ErrorResponse, "description": "Index needs synchronization"},
        422: {"model": ErrorResponse, "description": "Invalid request"},
        502: {"model": ErrorResponse, "description": "Invalid model response"},
        503: {"model": ErrorResponse, "description": "Local dependency unavailable"},
    },
)
def ask_documents(payload: AskRequest) -> AskResponse:
    """Return a cited answer in Portuguese or abstain with an empty citation list."""
    try:
        with connect() as db:
            result = ask(db, payload.question, payload.source)
    except SearchError as error:
        raise HTTPException(409, "Sync the selected index and retry.") from error
    except GenerationError as error:
        raise HTTPException(502, "Invalid response from the local model.") from error
    except psycopg.Error as error:
        raise HTTPException(503, "Check the local database.") from error
    except (
        OSError,
        HTTPClientError,
        ValueError,
        RuntimeError,
        KeyError,
        TypeError,
    ) as error:
        raise HTTPException(503, "Check local files, settings and Ollama.") from error

    return AskResponse(
        source=payload.source,
        answer=result.text,
        abstained=not result.citations,
        citations=[
            Evidence(
                path=item.hit.path,
                index=item.hit.index,
                heading=item.hit.heading,
                quote=item.quote,
            )
            for item in result.citations
        ],
    )
