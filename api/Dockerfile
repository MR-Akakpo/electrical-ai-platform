FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY engine /app/engine
COPY api /app/api
RUN pip install --no-cache-dir /app/engine /app/api

RUN useradd --create-home app
USER app

EXPOSE 8000
CMD ["uvicorn", "elec_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
