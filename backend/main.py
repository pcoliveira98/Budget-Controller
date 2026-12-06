from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import database
from .errors import (ConflictError, DomainError, ForbiddenError, InvalidInputError, InvalidReferenceError,
                     NotFoundError, TooManyRequestsError, UnauthorizedError)
from .routers import accounts, auth, categories, imports, recurring, rules, summary, transactions, user
from .routers.dependencies import current_user
from .security.body_limit import BodyLimit
from .settings import COOKIE_SECURE

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
MAX_BODY_BYTES = 5 * 1024 * 1024
ERROR_STATUS = {NotFoundError: 404, ConflictError: 409, InvalidInputError: 422, InvalidReferenceError: 400,
                UnauthorizedError: 401, ForbiddenError: 403, TooManyRequestsError: 429}
SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; style-src-attr 'unsafe-inline'; object-src 'none'; "
                               "base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin",
    **({"Strict-Transport-Security": "max-age=31536000"} if COOKIE_SECURE else {}),
}

app = FastAPI(title="Budget Controller", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(BodyLimit, max_bytes=MAX_BODY_BYTES)
database.init()

app.include_router(auth.router)
for module in (accounts, categories, transactions, recurring, rules, imports, summary, user):
    app.include_router(module.router, dependencies=[Depends(current_user)])


@app.exception_handler(DomainError)
async def domain_error(request, exc: DomainError):
    status = ERROR_STATUS.get(type(exc), 400)
    headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
    return JSONResponse(status_code=status, content={"detail": str(exc)}, headers=headers)


@app.middleware("http")
async def response_headers(request, call_next):
    response = await call_next(request)
    response.headers.update(SECURITY_HEADERS)
    response.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api") else "no-cache"
    return response


app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(FRONTEND_DIR / "index.html")
