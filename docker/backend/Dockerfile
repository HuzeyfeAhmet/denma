# Faz 4: gercek bagimliliklarla guncellendi, _temp_healthcheck.py silindi.
# NOT: Bu Dockerfile'in gercekten build alip almadigi bu ortamda (Windows, Docker kurulu
# degil) dogrulanmadi. Statik olarak gozden gecirilmistir; canli build/run dogrulamasi
# Faz 15.5 checkpoint'inde (Lubuntu ortaminda) toplu olarak yapilacaktir
# (bkz. CLAUDE.md "Checkpoint Dogrulama Stratejisi").

FROM python:3.12-slim AS builder

# Faz 15.5 checkpoint: onceki `0.11-python3.12-bookworm-slim` etiketi ghcr'de
# yok (astral kombine python etiketlerini tam surumle yayinliyor, minor'la degil).
# Lock uv 0.12 ile uretildiginden en guncel uv ile uyumlu rolling etiket kullanilir.
COPY --from=ghcr.io/astral-sh/uv:python3.12-bookworm-slim /usr/local/bin/uv /usr/local/bin/uv

WORKDIR /app

COPY apps/backend/pyproject.toml apps/backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY apps/backend/src ./src
RUN uv sync --frozen --no-dev


FROM python:3.12-slim AS runtime

RUN useradd --create-home --shell /bin/bash appuser

WORKDIR /app

COPY --from=builder /app/.venv ./.venv
COPY --from=builder /app/src ./src

ENV PATH="/app/.venv/bin:$PATH"

RUN chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

# Dev ortaminda --reload bayragi docker-compose.override.yml uzerinden eklenir;
# bu CMD prod'a da uygun kalir.
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
