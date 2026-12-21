FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY crawler /app/crawler
COPY tools /app/tools

RUN useradd --create-home --uid 10001 scanner \
    && mkdir -p /data \
    && chown -R scanner:scanner /app /data
USER scanner

ENTRYPOINT ["python", "-m", "crawler.scanner"]
CMD ["--input", "/data/level4_5_urls.csv", "--db", "/data/crawl.sqlite3"]
