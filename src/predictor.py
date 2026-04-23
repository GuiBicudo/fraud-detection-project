"""
pipeline/predictor.py
----------------------
Carrega o modelo treinado e executa as predições em batch.
"""

import logging
from pathlib import Path
from typing import List

import joblib
import pandas as pd

logger = logging.getLogger(__name__)


def load_model(model_path: str):
    """
    Carrega o pipeline sklearn serializado com joblib.

    Parâmetros
    ----------
    model_path : str — caminho para o arquivo .joblib

    Retorno
    -------
    Pipeline sklearn carregado.
    """
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Modelo não encontrado em: {model_path}\n"
            "Execute o notebook de treinamento para gerar o modelo, "
            "ou verifique se o volume está montado corretamente."
        )
    model = joblib.load(model_path)
    logger.info(f"Modelo carregado: {model_path}")
    logger.info(f"Tipo do modelo: {type(model).__name__}")
    return model


def run_predictions(
    df: pd.DataFrame,
    feature_cols: List[str],
    model,
    threshold: float = 0.5,
) -> pd.DataFrame:
    """
    Executa predições em batch usando o modelo carregado.

    Parâmetros
    ----------
    df : pd.DataFrame — DataFrame com features processadas
    feature_cols : List[str] — colunas usadas como entrada do modelo
    model : sklearn Pipeline — modelo serializado
    threshold : float — limiar de probabilidade (default: 0.5)
        Valores mais altos = mais conservador (menos falsos positivos)
        Valores mais baixos = mais agressivo (menos falsos negativos)

    Retorno
    -------
    pd.DataFrame com colunas adicionadas:
        - fraud_probability : float, probabilidade de fraude (0–1)
        - predicted_fraud   : int, 1 se fraude, 0 se legítimo
        - risk_level        : str, "LOW" | "MEDIUM" | "HIGH"
    """
    X = df[feature_cols]

    logger.info(f"Executando predições para {len(X):,} transações (threshold={threshold})...")

    # Probabilidade de fraude (classe 1)
    fraud_probabilities = model.predict_proba(X)[:, 1]

    df = df.copy()
    df["fraud_probability"] = fraud_probabilities.round(4)
    df["predicted_fraud"] = (fraud_probabilities >= threshold).astype(int)

    # Nível de risco baseado em faixas de probabilidade
    df["risk_level"] = pd.cut(
        fraud_probabilities,
        bins=[0, 0.3, 0.6, 1.0],
        labels=["LOW", "MEDIUM", "HIGH"],
        include_lowest=True,
    ).astype(str)

    n_fraud = df["predicted_fraud"].sum()
    n_high = (df["risk_level"] == "HIGH").sum()
    n_medium = (df["risk_level"] == "MEDIUM").sum()

    logger.info(f"Resultado: {n_fraud:,} fraudes detectadas")
    logger.info(f"  HIGH risk:   {n_high:,}")
    logger.info(f"  MEDIUM risk: {n_medium:,}")
    logger.info(f"  LOW risk:    {len(df) - n_high - n_medium:,}")

    return df
