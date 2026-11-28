# syntax=docker/dockerfile:1
ARG PYTHON_VERSION=3.12
FROM python:${PYTHON_VERSION}-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1 \
    VECLIB_MAXIMUM_THREADS=1 \
    WAF_HOST=0.0.0.0 \
    WAF_PORT=8080 \
    WAF_DB_PATH=/app/db/waf.db

RUN groupadd -r -g 1000 app && useradd -r -u 1000 -g app -d /app -s /usr/sbin/nologin app
WORKDIR /app

# Önce bağımlılıklar (katman önbelleği: kod değişince yeniden kurulmaz)
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY --chown=app:app . .
RUN mkdir -p /app/data /app/db && chown -R app:app /app/data /app/db

USER app
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.getenv('WAF_PORT','8080')+'/__waf__/login', timeout=3)" || exit 1

CMD ["python", "run.py"]