"""
utils/generate_sample_data.py
------------------------------
Utilitário para gerar dados de exemplo para testes do pipeline.
Uso: python utils/generate_sample_data.py --n 1000 --output /app/data/input/transactions.csv
"""

import argparse
import numpy as np
import pandas as pd


def generate(n_samples: int = 1000, fraud_rate: float = 0.02, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n_fraud = max(1, int(n_samples * fraud_rate))
    n_legit = n_samples - n_fraud

    merchant_categories = [
        "grocery", "gas_station", "restaurant", "online_retail",
        "electronics", "travel", "entertainment", "atm",
    ]

    def make(n, fraud):
        if fraud:
            amount = rng.lognormal(5.5, 1.5, n)
            hour = rng.integers(0, 24, n)
            foreign = rng.choice([0, 1], p=[0.3, 0.7], size=n)
            merchant = rng.choice(merchant_categories, p=[0.05,0.05,0.05,0.25,0.25,0.15,0.1,0.1], size=n)
            n_trans = rng.integers(3, 15, n)
            ratio = rng.uniform(2.0, 8.0, n)
            days = rng.integers(0, 2, n)
            card = rng.choice([0, 1], p=[0.7, 0.3], size=n)
            age = rng.integers(1, 180, n)
        else:
            amount = rng.lognormal(4.2, 0.9, n)
            hour = rng.integers(0, 24, n)
            foreign = rng.choice([0, 1], p=[0.93, 0.07], size=n)
            merchant = rng.choice(merchant_categories, p=[0.25,0.15,0.20,0.15,0.08,0.07,0.05,0.05], size=n)
            n_trans = rng.integers(1, 4, n)
            ratio = rng.uniform(0.5, 2.0, n)
            days = rng.integers(1, 30, n)
            card = rng.choice([0, 1], p=[0.2, 0.8], size=n)
            age = rng.integers(30, 3650, n)

        return pd.DataFrame({
            "amount": np.round(amount, 2),
            "hour": hour,
            "is_foreign": foreign,
            "merchant_category": merchant,
            "n_transactions_last_1h": n_trans,
            "avg_spend_ratio": np.round(ratio, 3),
            "days_since_last_transaction": days,
            "card_present": card,
            "user_age_days": age,
        })

    df = pd.concat([make(n_legit, False), make(n_fraud, True)]).sample(frac=1, random_state=seed).reset_index(drop=True)
    df.insert(0, "transaction_id", ["TXN" + str(i).zfill(8) for i in range(len(df))])
    return df


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=1000)
    parser.add_argument("--fraud-rate", type=float, default=0.02)
    parser.add_argument("--output", type=str, default="/app/data/input/transactions.csv")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    import os
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    df = generate(args.n, args.fraud_rate, args.seed)
    df.to_csv(args.output, index=False)
    print(f"✅ {len(df):,} transações geradas em {args.output}")
    print(f"   Fraudes: {(df['amount'] > 0).sum():,} linhas totais")
