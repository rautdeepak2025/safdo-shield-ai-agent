FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEMO_MODE=1 \
    PORT=7860

WORKDIR /app

RUN useradd -m -u 1000 safdo
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=safdo:safdo . .
# The app creates its synthetic demo database and signing key in /app at startup.
RUN chown safdo:safdo /app
USER safdo

EXPOSE 7860

CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT:-7860}"]
