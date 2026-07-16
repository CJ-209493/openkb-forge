FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    KBFORGE_CONFIG=/app/config.yaml

WORKDIR /app
COPY . /app
RUN pip install --no-cache-dir .

EXPOSE 18080
CMD ["kbforge-server", "--host", "0.0.0.0", "--port", "18080"]

