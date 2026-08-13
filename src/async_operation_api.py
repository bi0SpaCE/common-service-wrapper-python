#!/usr/bin/env python3
import asyncio
import logging
import uuid
from concurrent.futures import ThreadPoolExecutor

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse

from src.auth import create_token, require_auth
from src.model.aas import ExecutionState, OperationRecord, OperationResultResponse
from src.model.auth import TokenRequest, TokenResponse
from src.config import Config
from src.operation_logic import execute_operation

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

_config = Config()
_store: dict[str, OperationRecord] = {}
_executor = ThreadPoolExecutor(max_workers=_config.MAX_WORKERS)


def execute(record: OperationRecord):
    record.state = ExecutionState.RUNNING
    try:
        result = execute_operation(record.input_args, record.reporter)
        record.complete([result] if isinstance(result, dict) else list(result))
        log.debug("Operation %s COMPLETED", record.handle_id)
    except Exception as exc:
        record.fail(str(exc))
        log.warning("Operation %s FAILED", record.handle_id)


async def _run_operation(record: OperationRecord) -> None:
    """Runs execute in a thread pool (keeps event loop free)."""
    loop = asyncio.get_event_loop()

    try:
        await asyncio.wait_for(
            loop.run_in_executor(_executor, execute, record),
            timeout=_config.QUEUE_TIMEOUT_SEC,
        )
    except asyncio.TimeoutError:
        record.fail("Operation timeout exceeded")




# ┌─────────────────────────────────────────────────────────────┐
# │                         ROUTES                              │
# └─────────────────────────────────────────────────────────────┘
app = FastAPI(title="Async Operation API", version="1.0.0")
PREFIX = _config.API_PREFIX


# ── Auth ──────────────────────────────────────────────────────
@app.post(
    f"{PREFIX}/token",
    response_model=TokenResponse,
    tags=["Auth"],
    summary="Obtain a JWT bearer token",
)
async def get_token(body: TokenRequest) -> TokenResponse:
    log.log(msg=body, level=1)
    expected = _config.USERS.get(body.username)
    if not expected or expected != body.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return TokenResponse(access_token=create_token(body.username))


# ── Invoke ────────────────────────────────────────────────────
@app.post(
    f"{PREFIX}/invoke",
    status_code=202,
    tags=["Operations"],
    summary="Start an async operation",
    responses={
        202: {"description": "Accepted – follow the Location header to poll status"},
        400: {"description": "Malformed request body"},
        401: {"description": "Unauthorized"},
    },
)
async def invoke(
    request: Request,
    background_tasks: BackgroundTasks,
    _user: str = Depends(require_auth),
) -> Response:
    try:
        body: dict = await request.json()
    except Exception as e:
        print("URL", request.url)
        print(dict(request.headers))
        print("Exception:", e, flush=True)
        print("type(e):", type(e), flush=True)
        raise HTTPException(status_code=400, detail="Body must be valid JSON")

    handle_id = str(uuid.uuid4())
    record = OperationRecord(handle_id=handle_id, input_args=body)
    _store[handle_id] = record

    background_tasks.add_task(_run_operation, record)

    base = str(request.base_url).rstrip("/")
    location = f"{base}{PREFIX}/operation-status/{handle_id}"

    return Response(
        status_code=202,
        media_type="application/json",
        content=f'{{"handleId":"{handle_id}"}}',
        headers={"Location": location},
    )


# ── Status ────────────────────────────────────────────────────
@app.get(
    f"{PREFIX}/operation-status/{{handle_id}}",
    tags=["Operations"],
    summary="Poll operation status",
    responses={
        200: {"description": "Operation still running – body contains status"},
        302: {"description": "Operation finished – follow Location to result"},
        401: {"description": "Unauthorized"},
        404: {"description": "Unknown handleId"},
    },
)
async def get_status(
    handle_id: str,
    request: Request,
    _user: str = Depends(require_auth),
) -> Response:
    record = _store.get(handle_id)
    if record is None:
        raise HTTPException(404, f"No operation found for handle '{handle_id}'")

    if record.is_terminal:
        base = str(request.base_url).rstrip("/")
        location = f"{base}{PREFIX}/operation-result/{handle_id}"
        return Response(status_code=302, headers={"Location": location})

    return JSONResponse(
        status_code=200,
        content=record.as_status().model_dump(mode="json"),
    )


# ── Result ────────────────────────────────────────────────────
@app.get(
    f"{PREFIX}/operation-result/{'{handle_id}'}",
    response_model=OperationResultResponse,
    tags=["Operations"],
    summary="Retrieve final operation result",
    responses={
        200: {"description": "Operation result"},
        401: {"description": "Unauthorized"},
        404: {"description": "Unknown handleId"},
        409: {"description": "Operation has not finished yet"},
    },
)
async def get_result(
    handle_id: str,
    _user: str = Depends(require_auth),
) -> OperationResultResponse:
    record = _store.get(handle_id)
    if record is None:
        raise HTTPException(404, f"No operation found for handle '{handle_id}'")
    if not record.is_terminal:
        raise HTTPException(
            409, "Operation has not finished yet – keep polling /operation-status"
        )
    return record.as_result()
