"""
pipeline/ingestor.py
--------------------
Responsável por carregar e validar o arquivo CSV de transações.
"""

import logging
import pandas as pd
from pathlib import Path

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = {
    "transaction_id": str,
    "amount": float,
    "hour": int,
    "is_foreign": int,
    "merchant_category": str,
    "n_transactions_last_1h": int,
    "avg_spend_ratio": float,
    "days_since_last_transaction": int,
    "card_present": int,
    "user_age_days": int,
}


def load_transactions(filepath: str) -> pd.DataFrame:
    """
    Carrega o arquivo CSV de transações e valida o schema mínimo.

    Parâmetros
    ----------
    filepath : str
        Caminho para o arquivo .csv de entrada.

    Retorno
    -------
    pd.DataFrame com as transações brutas.

    Exceções
    --------
    FileNotFoundError : se o arquivo não existir.
    ValueError : se colunas obrigatórias estiverem ausentes.
    """
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Arquivo de entrada não encontrado: {filepath}")

    logger.debug(f"Lendo arquivo: {filepath}")
    df = pd.read_csv(filepath)

    # Validação de colunas obrigatórias
    missing = set(REQUIRED_COLUMNS.keys()) - set(df.columns)
    if missing:
        raise ValueError(
            f"Colunas obrigatórias ausentes no CSV: {missing}\n"
            f"Colunas esperadas: {list(REQUIRED_COLUMNS.keys())}"
        )

    # Coerção de tipos
    for col, dtype in REQUIRED_COLUMNS.items():
        try:
            df[col] = df[col].astype(dtype)
        except (ValueError, TypeError) as e:
            raise ValueError(f"Erro ao converter coluna '{col}' para {dtype}: {e}")

    # Validações de domínio
    if df["amount"].lt(0).any():
        n = df["amount"].lt(0).sum()
        logger.warning(f"{n} transações com valor negativo — serão descartadas.")
        df = df[df["amount"] >= 0]

    if df["hour"].lt(0).any() or df["hour"].gt(23).any():
        raise ValueError("Coluna 'hour' deve conter valores entre 0 e 23.")

    logger.info(f"Arquivo validado: {len(df):,} transações, {len(df.columns)} colunas.")
    return df
