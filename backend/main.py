import sqlite3
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import database
from .errors import (ConflictError, DomainError, InvalidInputError, NotFoundError, TooManyRequestsError,
                     UnauthorizedError)
from .routers import accounts, auth, categories, imports, rules, summary, transactions
from .routers.dependencies import current_user

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
ERROR_STATUS = {NotFoundError: 404, ConflictError: 409, InvalidInputError: 422, UnauthorizedError: 401,
                TooManyRequestsError: 429}

app = FastAPI(title="Budget Controller")
database.init()

app.include_router(auth.router)
for module in (accounts, categories, transactions, rules, imports, summary):
    app.include_router(module.router, dependencies=[Depends(current_user)])


@app.exception_handler(DomainError)
async def domain_error(request, exc: DomainError):
    status = ERROR_STATUS.get(type(exc), 400)
    headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
    return JSONResponse(status_code=status, content={"detail": str(exc)}, headers=headers)


@app.exception_handler(sqlite3.IntegrityError)
async def integrity_error(request, exc):
    return JSONResponse(status_code=400, content={"detail": "Referência inválida: a conta ou categoria não existe."})


@app.middleware("http")
async def no_cache(request, call_next):
    response = await call_next(request)
    if not request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-cache"
    return response


app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(FRONTEND_DIR / "index.html")
