FROM python:3.13.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PYTHONPATH=/app/src
CMD ["sh", "-c", "pytest -q && python -m bondval && python -m bondval.stress && python -m bondval.latency && python -m bondval.cli export /tmp/sample && python -m bondval.cli quote /tmp/sample"]
