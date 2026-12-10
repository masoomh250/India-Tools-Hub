FROM python:3.12-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/tmp

RUN apt-get update && apt-get install -y --no-install-recommends \
    libreoffice-writer \
    libreoffice-draw \
    fonts-liberation \
    fonts-crosextra-carlito \
    fonts-crosextra-caladea \
    fonts-dejavu-core \
    fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*

RUN python -m pip install --no-cache-dir pdf2docx==0.5.13

WORKDIR /app
COPY app.py /app/app.py
RUN useradd --create-home --uid 10001 renderer && chown -R renderer:renderer /app
USER renderer

EXPOSE 10000
CMD ["python", "/app/app.py"]
