FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY backend/ ./backend/
RUN pip install --no-cache-dir . && useradd --uid 10001 --create-home derms
COPY --from=frontend /build/dist ./frontend/dist
COPY secrets/opendss.example.json secrets/ollama.example.json ./secrets/
RUN mkdir -p /app/data/runtime && chown -R derms:derms /app/data
USER derms
ENV DERMS_BIND_HOST=127.0.0.1 DERMS_PORT=8088 DERMS_OPENDSS_URL=http://127.0.0.1:8000
CMD ["python", "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8088"]
