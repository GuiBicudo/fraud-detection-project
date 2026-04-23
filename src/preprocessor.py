"""
pipeline/preprocessor.py
-------------------------
Pré-processamento das transações brutas: engenharia de features e encoding.
Deve ser idêntico ao pré-processamento aplicado no notebook de treinamento.
"""

import json
import logging
from pathlib import Path
from typing import Tuple, List

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

FEATURE_COLUMNS_PATH = "/app/config/feature_columns.json"

MERCHANT_CATEGORIES = [
    "grocery", "gas_station", "restaurant", "online_retail",
    "electronics", "travel", "entertainment", "atm",
]


def preprocess_transactions(df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    """
    Aplica engenharia de features e encoding ao DataFrame bruto.

    Transformações:
    - log_amount: log(1 + amount) para reduzir skewness
    - is_night: 1 se a transação ocorreu entre 22h e 5h59
    - high_velocity: 1 se houve >= 5 transações na última hora
    - new_account: 1 se a conta tem menos de 30 dias
    - One-hot encoding de merchant_category

    Parâmetros
    ----------
    df : pd.DataFrame — dados brutos (saída do ingestor)

    Retorno
    -------
    df_processed : pd.DataFrame com todas as features
    feature_cols : List[str] lista de colunas usadas como features
    """
    df = df.copy()

    # Engenharia de features
    df["log_amount"] = np.log1p(df["amount"])
    df["is_night"] = df["hour"].apply(lambda h: 1 if h < 6 or h >= 22 else 0).astype(int)
    df["high_velocity"] = (df["n_transactions_last_1h"] >= 5).astype(int)
    df["new_account"] = (df["user_age_days"] < 30).astype(int)

    # One-hot encoding de merchant_category
    # Garante todas as categorias conhecidas, mesmo que ausentes no batch atual
    for cat in MERCHANT_CATEGORIES:
        col_name = f"cat_{cat}"
        df[col_name] = (df["merchant_category"] == cat).astype(int)

    # Carregar lista de features esperadas pelo modelo
    feature_cols = _load_feature_columns()

    # Garantir que todas as colunas existam (preencher com 0 se ausente)
    for col in feature_cols:
        if col not in df.columns:
            logger.warning(f"Coluna '{col}' ausente — preenchida com 0.")
            df[col] = 0

    # Verificar NaN nas features
    nan_counts = df[feature_cols].isnull().sum()
    cols_with_nan = nan_counts[nan_counts > 0]
    if not cols_with_nan.empty:
        logger.warning(f"NaN encontrados, serão preenchidos com 0:\n{cols_with_nan}")
        df[feature_cols] = df[feature_cols].fillna(0)

    logger.info(f"Pré-processamento concluído: {len(feature_cols)} features para {len(df):,} amostras.")
    return df, feature_cols


def _load_feature_columns() -> List[str]:
    """Carrega a lista canônica de features usada no treinamento."""
    path = Path(FEATURE_COLUMNS_PATH)
    if path.exists():
        with open(path) as f:
            cols = json.load(f)
        logger.debug(f"Feature columns carregadas de {FEATURE_COLUMNS_PATH}")
        return cols

    # Fallback: construir manualmente se o arquivo não existir
    logger.warning(
        f"Arquivo {FEATURE_COLUMNS_PATH} não encontrado. Usando lista de fallback."
    )
    base = [
        "log_amount", "hour", "is_foreign", "n_transactions_last_1h",
        "avg_spend_ratio", "days_since_last_transaction",
        "card_present", "user_age_days", "is_night", "high_velocity", "new_account",
    ]
    cat_cols = [f"cat_{c}" for c in MERCHANT_CATEGORIES]
    return base + cat_cols
