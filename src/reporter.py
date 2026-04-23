"""
pipeline/reporter.py
---------------------
Gera relatórios de saída após as predições.
Produz arquivo CSV com todas as transações anotadas e JSON com sumário executivo.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List

import pandas as pd

logger = logging.getLogger(__name__)

OUTPUT_COLUMNS = [
    "transaction_id",
    "amount",
    "merchant_category",
    "hour",
    "is_foreign",
    "card_present",
    "fraud_probability",
    "predicted_fraud",
    "risk_level",
]


def generate_report(
    df: pd.DataFrame,
    output_dir: str,
    report_format: str = "both",
) -> List[str]:
    """
    Salva os resultados da predição em CSV e/ou JSON.

    Parâmetros
    ----------
    df : pd.DataFrame — DataFrame com predições
    output_dir : str — diretório de saída
    report_format : str — "csv", "json" ou "both"

    Retorno
    -------
    List[str] com os caminhos dos arquivos gerados.
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    saved_paths = []

    # Selecionar colunas existentes
    cols = [c for c in OUTPUT_COLUMNS if c in df.columns]
    df_out = df[cols].copy()

    if report_format in ("csv", "both"):
        csv_path = output_path / f"predictions_{timestamp}.csv"
        df_out.to_csv(csv_path, index=False)
        logger.debug(f"CSV salvo: {csv_path}")
        saved_paths.append(str(csv_path))

    if report_format in ("json", "both"):
        summary = _build_summary(df, timestamp)
        json_path = output_path / f"summary_{timestamp}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        logger.debug(f"JSON salvo: {json_path}")
        saved_paths.append(str(json_path))

    # Log do sumário no console
    _log_summary(df)
    return saved_paths


def _build_summary(df: pd.DataFrame, timestamp: str) -> dict:
    """Constrói o sumário executivo em formato dict."""
    n_total = len(df)
    n_fraud = int(df["predicted_fraud"].sum())
    n_high = int((df["risk_level"] == "HIGH").sum())
    n_medium = int((df["risk_level"] == "MEDIUM").sum())
    n_low = int((df["risk_level"] == "LOW").sum())

    fraud_df = df[df["predicted_fraud"] == 1]
    legit_df = df[df["predicted_fraud"] == 0]

    # Top categorias fraudulentas
    top_fraud_cats = (
        fraud_df["merchant_category"].value_counts().head(5).to_dict()
        if "merchant_category" in df.columns else {}
    )

    return {
        "execution_timestamp": timestamp,
        "total_transactions": n_total,
        "fraud_detected": n_fraud,
        "fraud_rate_pct": round(n_fraud / n_total * 100, 4) if n_total > 0 else 0,
        "risk_breakdown": {
            "HIGH": n_high,
            "MEDIUM": n_medium,
            "LOW": n_low,
        },
        "financial_exposure": {
            "total_amount_all": round(float(df["amount"].sum()), 2) if "amount" in df.columns else None,
            "total_amount_fraud": round(float(fraud_df["amount"].sum()), 2) if "amount" in fraud_df.columns else None,
            "avg_fraud_amount": round(float(fraud_df["amount"].mean()), 2) if len(fraud_df) > 0 else 0,
            "avg_legit_amount": round(float(legit_df["amount"].mean()), 2) if len(legit_df) > 0 else 0,
        },
        "top_fraud_merchant_categories": top_fraud_cats,
        "avg_fraud_probability": round(float(df["fraud_probability"].mean()), 4),
    }


def _log_summary(df: pd.DataFrame):
    """Imprime o sumário no logger."""
    n_total = len(df)
    n_fraud = int(df["predicted_fraud"].sum())
    fraud_amount = df[df["predicted_fraud"] == 1]["amount"].sum() if "amount" in df.columns else 0

    logger.info("─" * 50)
    logger.info("  SUMÁRIO DA EXECUÇÃO")
    logger.info("─" * 50)
    logger.info(f"  Total de transações analisadas : {n_total:>10,}")
    logger.info(f"  Fraudes detectadas             : {n_fraud:>10,}")
    logger.info(f"  Taxa de fraude                 : {n_fraud/n_total*100:>9.2f}%")
    logger.info(f"  Valor total em risco (R$)       : {fraud_amount:>10,.2f}")
    logger.info(f"  Risco HIGH                     : {(df['risk_level']=='HIGH').sum():>10,}")
    logger.info(f"  Risco MEDIUM                   : {(df['risk_level']=='MEDIUM').sum():>10,}")
    logger.info("─" * 50)
