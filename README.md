# 🔍 Fraud Detection Pipeline

> **Pipeline offline de detecção de fraudes em transações financeiras.**  
> Processa lotes de transações em CSV, aplica um modelo de Machine Learning e gera relatórios classificando cada transação como legítima ou fraudulenta, com nível de risco associado.

---

## Sumário

- [Visão Geral](#visão-geral)
- [Arquitetura do Projeto](#arquitetura-do-projeto)
- [Pré-requisitos](#pré-requisitos)
- [Estrutura de Diretórios](#estrutura-de-diretórios)
- [Como Executar](#como-executar)
  - [1. Preparar o ambiente](#1-preparar-o-ambiente)
  - [2. Treinar o modelo (notebook)](#2-treinar-o-modelo-notebook)
  - [3. Preparar os dados de entrada](#3-preparar-os-dados-de-entrada)
  - [4. Executar o pipeline](#4-executar-o-pipeline)
- [Formato dos Dados de Entrada](#formato-dos-dados-de-entrada)
- [Formato dos Resultados](#formato-dos-resultados)
- [Configurações e Parâmetros](#configurações-e-parâmetros)
- [O que acontece durante a execução](#o-que-acontece-durante-a-execução)
- [Interpretação dos Resultados](#interpretação-dos-resultados)
- [Reproduzindo com Dados Sintéticos](#reproduzindo-com-dados-sintéticos)
- [Observações e Conclusões](#observações-e-conclusões)

---

## Visão Geral

Este projeto transforma um notebook exploratório de detecção de fraudes em um **produto de software containerizado para execução offline (batch)**.

**Caso de uso principal:** Uma instituição financeira possui um arquivo CSV exportado do seu sistema transacional ao final de cada dia (ou em intervalos definidos). O pipeline recebe esse arquivo, analisa cada transação e devolve um relatório indicando quais transações têm alta probabilidade de serem fraudulentas — permitindo que a equipe de risco atue de forma priorizada.

**Modelo utilizado:** O melhor entre Regressão Logística, Random Forest e Gradient Boosting, selecionado automaticamente pelo notebook com base na métrica ROC-AUC. O modelo é treinado com a técnica **SMOTE** (Synthetic Minority Over-sampling Technique) para lidar com o forte desbalanceamento de classes típico em dados de fraude (~1,5% de fraudes).

---

## Arquitetura do Projeto

```
┌─────────────────────────────────────────────────────────────────┐
│                     PIPELINE OFFLINE                            │
│                                                                 │
│  [CSV de entrada]                                               │
│       │                                                         │
│       ▼                                                         │
│  ┌──────────┐   ┌────────────────┐   ┌──────────┐   ┌────────┐ │
│  │ Ingestor │ → │ Preprocessador │ → │ Preditor │ → │Reporter│ │
│  └──────────┘   └────────────────┘   └──────────┘   └────────┘ │
│       │                │                   │              │     │
│  Valida schema    Engenharia de        Carrega modelo  Gera CSV │
│  e tipos          features             .joblib e       e JSON   │
│                   (log, dummies,       calcula prob.   de saída │
│                   flags)               e risco                  │
│                                                                 │
│  [CSV + JSON de saída]                                          │
└─────────────────────────────────────────────────────────────────┘
```

---

## Pré-requisitos

| Ferramenta | Versão mínima | Uso |
|---|---|---|
| Docker | 24.x | Containerização |
| Docker Compose | 2.x | Orquestração |
| Python | 3.10+ | Execução do notebook (treinamento) |
| JupyterLab | 4.x | Execução do notebook |

> **Nota:** O pipeline em produção roda inteiramente via Docker. Python e Jupyter são necessários apenas para re-treinar o modelo.

---

## Estrutura de Diretórios

```
fraud-detection/
│
├── notebook/
│   └── fraud_detection.ipynb       # Notebook de exploração e treinamento
│
├── src/
│   ├── pipeline_runner.py          # Ponto de entrada do pipeline
│   └── pipeline/
│       ├── ingestor.py             # Carregamento e validação do CSV
│       ├── preprocessor.py         # Engenharia de features
│       ├── predictor.py            # Predições com o modelo
│       └── reporter.py             # Geração dos relatórios
│   └── utils/
│       └── generate_sample_data.py # Gerador de dados sintéticos para teste
│
├── config/
│   ├── feature_columns.json        # Lista canônica de features (gerada pelo notebook)
│   └── model_metadata.json         # Metadados do modelo treinado (gerado pelo notebook)
│
├── data/
│   ├── input/                      # Coloque aqui o transactions.csv antes de rodar
│   └── output/                     # Relatórios gerados pelo pipeline
│
├── models/
│   └── fraud_detector.joblib       # Modelo treinado (gerado pelo notebook)
│
├── logs/
│   └── pipeline.log                # Log de execução
│
├── docs/
│   ├── eda_analysis.png            # Gráficos da análise exploratória
│   ├── model_comparison.png        # Curvas ROC e Precision-Recall
│   └── feature_importance.png      # Importância das features
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

---

## Como Executar

### 1. Preparar o ambiente

```bash
# Clone o repositório
git clone https://github.com/<seu-usuario>/fraud-detection.git
cd fraud-detection

# Copie o arquivo de configuração de ambiente
cp .env.example .env

# Crie os diretórios necessários
mkdir -p data/input data/output logs src/models
```

### 2. Treinar o modelo (notebook)

O modelo precisa ser treinado **uma vez** antes da primeira execução do pipeline.

```bash
# Instale as dependências Python localmente
pip install -r requirements.txt

# Inicie o JupyterLab
jupyter lab notebook/

# Abra o arquivo fraud_detection.ipynb e execute todas as células (Kernel > Restart & Run All)
```

Após a execução do notebook, os seguintes arquivos serão gerados automaticamente:
- `src/models/fraud_detector.joblib` — modelo serializado
- `config/feature_columns.json` — lista de features
- `config/model_metadata.json` — métricas e metadados do modelo

> ⚠️ **Importante:** Não pule esta etapa. O pipeline depende do modelo treinado.

### 3. Preparar os dados de entrada

Coloque o arquivo CSV com as transações em `data/input/transactions.csv`.

Veja a seção [Formato dos Dados de Entrada](#formato-dos-dados-de-entrada) para o schema esperado.

**Não tem dados reais?** Use o gerador de dados sintéticos:

```bash
# Gera 5.000 transações sintéticas de teste
docker compose --profile tools run gen-data

# Personalizando:
N_SAMPLES=10000 FRAUD_RATE=0.03 docker compose --profile tools run gen-data
```

### 4. Executar o pipeline

```bash
# Build da imagem (apenas na primeira vez ou após alterações no código)
docker compose build

# Executar o pipeline com as configurações padrão do .env
docker compose run pipeline

# Executar com parâmetros customizados
docker compose run pipeline \
  --input /app/data/input/transactions.csv \
  --threshold 0.4 \
  --report-format csv
```

Os resultados estarão em `data/output/` e os logs em `logs/pipeline.log`.

---

## Formato dos Dados de Entrada

O arquivo de entrada deve ser um **CSV com cabeçalho** contendo obrigatoriamente as seguintes colunas:

| Coluna | Tipo | Descrição | Exemplo |
|---|---|---|---|
| `transaction_id` | string | Identificador único da transação | `TXN00000001` |
| `amount` | float | Valor da transação em moeda local | `254.90` |
| `hour` | int | Hora do dia em que ocorreu (0–23) | `14` |
| `is_foreign` | int (0/1) | 1 se a transação é em país diferente do usuário | `0` |
| `merchant_category` | string | Categoria do estabelecimento | `grocery` |
| `n_transactions_last_1h` | int | Nº de transações do usuário na última hora | `2` |
| `avg_spend_ratio` | float | Razão entre o valor atual e o gasto médio histórico | `1.35` |
| `days_since_last_transaction` | int | Dias desde a última transação do usuário | `3` |
| `card_present` | int (0/1) | 1 se o cartão físico estava presente | `1` |
| `user_age_days` | int | Idade da conta do usuário em dias | `730` |

**Valores aceitos para `merchant_category`:**
`grocery`, `gas_station`, `restaurant`, `online_retail`, `electronics`, `travel`, `entertainment`, `atm`

**Exemplo de CSV válido:**

```csv
transaction_id,amount,hour,is_foreign,merchant_category,n_transactions_last_1h,avg_spend_ratio,days_since_last_transaction,card_present,user_age_days
TXN00000001,152.40,10,0,grocery,1,0.95,5,1,1200
TXN00000002,3200.00,3,1,electronics,7,5.20,0,0,15
TXN00000003,45.90,12,0,restaurant,1,1.10,2,1,890
```

> **Tolerâncias do pipeline:** Transações com `amount` negativo são automaticamente descartadas com aviso. Colunas de features ausentes são preenchidas com `0` com aviso no log.

---

## Formato dos Resultados

### Arquivo CSV de predições (`predictions_YYYYMMDD_HHMMSS.csv`)

Contém todas as transações originais com as seguintes colunas adicionadas:

| Coluna | Tipo | Descrição |
|---|---|---|
| `fraud_probability` | float (0–1) | Probabilidade estimada de fraude |
| `predicted_fraud` | int (0/1) | 1 = fraude detectada, 0 = legítima |
| `risk_level` | string | `LOW` (0–30%), `MEDIUM` (30–60%), `HIGH` (60–100%) |

**Exemplo de saída:**

```csv
transaction_id,amount,merchant_category,hour,is_foreign,card_present,fraud_probability,predicted_fraud,risk_level
TXN00000001,152.40,grocery,10,0,1,0.0312,0,LOW
TXN00000002,3200.00,electronics,3,1,0,0.8741,1,HIGH
TXN00000003,45.90,restaurant,12,0,1,0.0218,0,LOW
```

### Arquivo JSON de sumário (`summary_YYYYMMDD_HHMMSS.json`)

Sumário executivo da execução, ideal para integrações e dashboards:

```json
{
  "execution_timestamp": "20240915_143022",
  "total_transactions": 5000,
  "fraud_detected": 98,
  "fraud_rate_pct": 1.96,
  "risk_breakdown": {
    "HIGH": 98,
    "MEDIUM": 203,
    "LOW": 4699
  },
  "financial_exposure": {
    "total_amount_all": 1284503.20,
    "total_amount_fraud": 89234.50,
    "avg_fraud_amount": 910.56,
    "avg_legit_amount": 252.31
  },
  "top_fraud_merchant_categories": {
    "electronics": 28,
    "online_retail": 25,
    "atm": 19
  },
  "avg_fraud_probability": 0.0312
}
```

---

## Configurações e Parâmetros

### Variáveis de ambiente (`.env`)

| Variável | Padrão | Descrição |
|---|---|---|
| `FRAUD_THRESHOLD` | `0.5` | Limiar de probabilidade para classificar como fraude |
| `REPORT_FORMAT` | `both` | Formato de saída: `csv`, `json` ou `both` |
| `N_SAMPLES` | `5000` | Nº de amostras geradas pelo serviço `gen-data` |
| `FRAUD_RATE` | `0.02` | Taxa de fraude nos dados sintéticos |

### Argumento `--threshold` em detalhes

O threshold controla o trade-off entre **precision** e **recall**:

| Threshold | Efeito | Quando usar |
|---|---|---|
| `0.3` | Mais sensível — captura mais fraudes, mais falsos alarmes | Alta tolerância a falsos positivos |
| `0.5` | Equilíbrio padrão | Uso geral |
| `0.7` | Conservador — menos alarmes falsos, pode deixar passar fraudes | Quando o custo de bloquear legítimas é alto |

---

## O que acontece durante a execução

Ao executar `docker compose run pipeline`, o seguinte ocorre em sequência:

1. **[1/4] Ingestão:** O arquivo `transactions.csv` é lido e validado. Colunas obrigatórias são verificadas e tipos de dados são coercidos. Transações com valores negativos são descartadas com aviso.

2. **[2/4] Pré-processamento:** Novas features são calculadas:
   - `log_amount` — escala logarítmica do valor (reduz o efeito de outliers)
   - `is_night` — flag para transações entre 22h e 5h59
   - `high_velocity` — flag para ≥ 5 transações na última hora
   - `new_account` — flag para contas com menos de 30 dias
   - One-hot encoding da categoria do merchant

3. **[3/4] Predição:** O modelo `.joblib` é carregado e aplicado a todas as transações. Cada transação recebe uma probabilidade de fraude (0–1) e um nível de risco (LOW/MEDIUM/HIGH).

4. **[4/4] Relatório:** Os resultados são salvos em `data/output/` e um sumário executivo é exibido no terminal e no log.

**Exemplo de saída no terminal:**

```
2024-09-15 14:30:22 [INFO] ============================================================
2024-09-15 14:30:22 [INFO]   PIPELINE DE DETECÇÃO DE FRAUDES — EXECUÇÃO OFFLINE
2024-09-15 14:30:22 [INFO] ============================================================
2024-09-15 14:30:22 [INFO] [1/4] Carregando transações...
2024-09-15 14:30:22 [INFO]       5.000 transações carregadas.
2024-09-15 14:30:23 [INFO] [2/4] Pré-processando features...
2024-09-15 14:30:23 [INFO]       19 features geradas.
2024-09-15 14:30:23 [INFO] [3/4] Carregando modelo e executando predições...
2024-09-15 14:30:24 [INFO]       Fraudes detectadas: 98 (1.96%)
2024-09-15 14:30:24 [INFO] [4/4] Gerando relatório de resultados...
2024-09-15 14:30:24 [INFO] ──────────────────────────────────────────────────
2024-09-15 14:30:24 [INFO]   SUMÁRIO DA EXECUÇÃO
2024-09-15 14:30:24 [INFO] ──────────────────────────────────────────────────
2024-09-15 14:30:24 [INFO]   Total de transações analisadas :      5.000
2024-09-15 14:30:24 [INFO]   Fraudes detectadas             :         98
2024-09-15 14:30:24 [INFO]   Taxa de fraude                 :      1.96%
2024-09-15 14:30:24 [INFO]   Valor total em risco (R$)       :  89.234,50
2024-09-15 14:30:24 [INFO] ──────────────────────────────────────────────────
2024-09-15 14:30:25 [INFO] ============================================================
2024-09-15 14:30:25 [INFO]   Pipeline concluído em 3.1s
2024-09-15 14:30:25 [INFO] ============================================================
```

---

## Reproduzindo com Dados Sintéticos

Para testar o pipeline do zero sem dados reais:

```bash
# 1. Clone e entre no diretório
git clone https://github.com/<seu-usuario>/fraud-detection.git
cd fraud-detection

# 2. Crie os diretórios
mkdir -p data/input data/output logs src/models

# 3. Instale dependências e treine o modelo
pip install -r requirements.txt
jupyter lab  # execute o notebook fraud_detection.ipynb

# 4. Gere dados de teste
docker compose build
docker compose --profile tools run gen-data

# 5. Execute o pipeline
docker compose run pipeline
```

Os resultados estarão em `data/output/`.

---

## Observações e Conclusões

### Sobre o modelo escolhido

Durante os experimentos, o **Gradient Boosting** consistentemente superou os demais modelos em ROC-AUC e Average Precision, especialmente em baixos limiares de probabilidade — o cenário mais crítico para detecção de fraude. O Random Forest ficou próximo e é uma boa alternativa quando velocidade de treinamento é prioritária.

### Sobre o desbalanceamento de classes

O SMOTE se mostrou eficaz para elevar o recall sem degradar muito a precision. A alternativa `class_weight='balanced'` nos modelos foi igualmente útil como regularização adicional.

### Sobre o threshold

O valor padrão de `0.5` é um ponto de partida. Na prática, recomenda-se calibrar o threshold de acordo com o custo do negócio: em fraudes financeiras, o custo de um falso negativo (fraude não detectada) costuma ser muito maior que o de um falso positivo (alarme indevido). Considere thresholds entre `0.3` e `0.4` para uso real.

### Limitações

- O modelo atual não incorpora features temporais sequenciais (e.g., séries de transações de um mesmo usuário).
- Não há retreinamento automático — o modelo deve ser retreinado periodicamente à medida que padrões de fraude evoluem.
- Para produção real, recomenda-se integrar com MLflow ou similar para versionamento de modelos.
