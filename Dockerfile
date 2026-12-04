FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    APP_NAME=AmaziCare

RUN groupadd --system --gid 10001 amazicare \
    && useradd --system --uid 10001 --gid amazicare \
       --no-create-home --shell /usr/sbin/nologin amazicare
WORKDIR /app
COPY --chown=10001:10001 app/ /app/
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8080/api/health', timeout=2).read()"
CMD ["python", "-m", "server"]
