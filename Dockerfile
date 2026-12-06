FROM python:3.12-slim AS python-base

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt ./backend/
RUN pip install --no-cache-dir -r backend/requirements.txt


FROM python-base AS backend-test

COPY backend/requirements-dev.txt ./backend/
RUN pip install --no-cache-dir -r backend/requirements-dev.txt
COPY backend ./backend
COPY frontend/index.html frontend/style.css ./frontend/
COPY frontend/js ./frontend/js
COPY frontend/vendor ./frontend/vendor
CMD ["pytest", "-c", "backend/pyproject.toml"]


FROM node:24-alpine AS frontend-test

ENV TZ=America/Sao_Paulo
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend ./
CMD ["npm", "test"]


FROM python-base AS app

COPY backend ./backend
RUN rm -rf backend/tests backend/pyproject.toml backend/requirements-dev.txt
COPY frontend/index.html frontend/style.css ./frontend/
COPY frontend/js ./frontend/js
COPY frontend/vendor ./frontend/vendor
EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
