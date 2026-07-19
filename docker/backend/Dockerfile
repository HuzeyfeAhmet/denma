# NOT: Bu Dockerfile Faz 4'te gerçek bağımlılıklarla (requirements.txt/pyproject.toml,
# FastAPI uygulaması) güncellenecektir. Şu an sadece _temp_healthcheck.py'yi çalıştırır.
FROM python:3.12-slim

RUN useradd --create-home --shell /bin/bash appuser

WORKDIR /app

COPY apps/backend/src/_temp_healthcheck.py ./_temp_healthcheck.py

RUN chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

CMD ["python", "_temp_healthcheck.py"]
