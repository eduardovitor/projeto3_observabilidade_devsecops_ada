FROM openpolicyagent/opa:1.4.2-static AS opa-bin

FROM python:3.12-slim

COPY --from=opa-bin /opa /usr/local/bin/opa

RUN useradd --create-home --shell /bin/bash appuser
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY templates/ ./templates/

USER appuser
EXPOSE 8080

CMD ["python", "app.py"]
