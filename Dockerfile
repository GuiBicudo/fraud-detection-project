# ─────────────────────────────────────────────────────────────────────────────
# Dockerfile — Pipeline Offline de Detecção de Fraudes
# ─────────────────────────────────────────────────────────────────────────────
FROM python:3.11-slim

LABEL maintainer="fraud-detection-pipeline"
LABEL description="Pipeline offline de detecção de fraudes em transações financeiras"

# Evitar prompts interativos durante o build
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

# Dependências do sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Instalar dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código-fonte
COPY src/ ./src/
COPY config/ ./config/

# Criar diretórios de dados e logs (serão sobrescritos por volumes)
RUN mkdir -p /app/data/input /app/data/output /app/logs /app/models

# Usuário não-root para segurança
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Ponto de entrada padrão
ENTRYPOINT ["python", "src/pipeline_runner.py"]

# Argumentos padrão (podem ser sobrescritos)
CMD ["--input", "/app/data/input/transactions.csv", \
     "--output-dir", "/app/data/output", \
     "--model-path", "/app/models/fraud_detector.joblib", \
     "--threshold", "0.5", \
     "--report-format", "both"]
