import sqlite3
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import database
from .errors import ConflictError, DomainError, InvalidInputError, NotFoundError
from .routers import accounts, categories, imports, rules, summary, transactions

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
ERROR_STATUS = {NotFoundError: 404, ConflictError: 409, InvalidInputError: 422}

app = FastAPI(title="Budget Controller")
database.init()

for module in (accounts, categories, transactions, rules, imports, summary):
    app.include_router(module.router)


@app.exception_handler(DomainError)
async def domain_error(request, exc: DomainError):
    return JSONResponse(status_code=ERROR_STATUS.get(type(exc), 400), content={"detail": str(exc)})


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
