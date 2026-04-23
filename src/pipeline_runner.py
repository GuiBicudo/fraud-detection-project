"""
pipeline_runner.py
------------------
Ponto de entrada principal do pipeline de detecção de fraudes.
Executa as etapas: ingestão → pré-processamento → predição → geração de relatório.
"""

import argparse
import logging
import sys
import time
from pathlib import Path

from pipeline.ingestor import load_transactions
from pipeline.preprocessor import preprocess_transactions
from pipeline.predictor import load_model, run_predictions
from pipeline.reporter import generate_report

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("/app/logs/pipeline.log"),
    ],
)
logger = logging.getLogger(__name__)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Pipeline offline de detecção de fraudes em transações financeiras."
    )
    parser.add_argument(
        "--input",
        type=str,
        default="/app/data/input/transactions.csv",
        help="Caminho para o arquivo CSV de entrada com as transações.",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="/app/data/output",
        help="Diretório onde os resultados serão salvos.",
    )
    parser.add_argument(
        "--model-path",
        type=str,
        default="/app/models/fraud_detector.joblib",
        help="Caminho para o modelo treinado (.joblib).",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="Limiar de probabilidade para classificar como fraude (0-1). Padrão: 0.5",
    )
    parser.add_argument(
        "--report-format",
        type=str,
        choices=["csv", "json", "both"],
        default="both",
        help="Formato do relatório de saída.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    start_time = time.time()

    logger.info("=" * 60)
    logger.info("  PIPELINE DE DETECÇÃO DE FRAUDES — EXECUÇÃO OFFLINE")
    logger.info("=" * 60)
    logger.info(f"Entrada:   {args.input}")
    logger.info(f"Saída:     {args.output_dir}")
    logger.info(f"Threshold: {args.threshold}")

    # Garantir diretórios
    Path(args.output_dir).mkdir(parents=True, exist_ok=True)
    Path("/app/logs").mkdir(parents=True, exist_ok=True)

    try:
        # 1. Ingestão
        logger.info("[1/4] Carregando transações...")
        df_raw = load_transactions(args.input)
        logger.info(f"      {len(df_raw):,} transações carregadas.")

        # 2. Pré-processamento
        logger.info("[2/4] Pré-processando features...")
        df_processed, feature_cols = preprocess_transactions(df_raw)
        logger.info(f"      {len(feature_cols)} features geradas.")

        # 3. Predição
        logger.info("[3/4] Carregando modelo e executando predições...")
        model = load_model(args.model_path)
        df_results = run_predictions(df_processed, feature_cols, model, args.threshold)
        n_fraud = df_results["predicted_fraud"].sum()
        logger.info(f"      Fraudes detectadas: {n_fraud:,} ({n_fraud/len(df_results)*100:.2f}%)")

        # 4. Relatório
        logger.info("[4/4] Gerando relatório de resultados...")
        report_paths = generate_report(df_results, args.output_dir, args.report_format)
        for path in report_paths:
            logger.info(f"      Relatório salvo: {path}")

    except FileNotFoundError as e:
        logger.error(f"Arquivo não encontrado: {e}")
        sys.exit(1)
    except Exception as e:
        logger.exception(f"Erro inesperado no pipeline: {e}")
        sys.exit(1)

    elapsed = time.time() - start_time
    logger.info("=" * 60)
    logger.info(f"  Pipeline concluído em {elapsed:.1f}s")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
