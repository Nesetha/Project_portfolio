
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "processed" / "soc_synthetic.csv"
MODEL_DIR = ROOT / "ml" / "models"

TARGET = "soc_g_kg"
SEED = 42
N_TREES = 25
MAX_DEPTH = 8
MIN_LEAF = 10
N_SPLIT_CANDIDATES = 16

NUMERIC = [
    "year",
    "exp_year",
    "pH.soil1",
    "average annual temperature",
    "average annual precipitation",
    "average elevation",
]
CATEGORICAL = [
    "country",
    "main_descriptor",
    "depth",
    "labmethod",
    "crop",
    "soil type",
]


def build_tree(X, y, rng, depth=0):
    """Build one regression tree using randomized feature/split selection."""
    node = {"value": float(np.mean(y))}
    n = len(y)

    if depth >= MAX_DEPTH or n < 2 * MIN_LEAF:
        return node

    parent_sse = float(np.sum((y - y.mean()) ** 2))
    if parent_sse <= 1e-12:
        return node

    feature_count = max(1, int(np.sqrt(X.shape[1])))
    features = rng.choice(
        X.shape[1], size=min(feature_count, X.shape[1]), replace=False
    )

    best_gain = 0.0
    best_split = None

    for feature in features:
        order = np.argsort(X[:, feature], kind="stable")
        values = X[order, feature]
        targets = y[order]

        # Candidate split positions between distinct feature values.
        possible = np.flatnonzero(values[:-1] < values[1:]) + 1
        possible = possible[
            (possible >= MIN_LEAF) & (possible <= n - MIN_LEAF)
        ]

        if len(possible) == 0:
            continue

        if len(possible) > N_SPLIT_CANDIDATES:
            positions = np.linspace(
                0, len(possible) - 1,
                N_SPLIT_CANDIDATES, dtype=int
            )
            possible = possible[positions]

        cumulative = np.cumsum(targets)
        cumulative_sq = np.cumsum(targets ** 2)
        total = cumulative[-1]
        total_sq = cumulative_sq[-1]

        for pos in possible:
            left_sum = cumulative[pos - 1]
            left_sq = cumulative_sq[pos - 1]
            right_sum = total - left_sum
            right_sq = total_sq - left_sq

            left_sse = left_sq - left_sum ** 2 / pos
            right_n = n - pos
            right_sse = right_sq - right_sum ** 2 / right_n
            gain = parent_sse - left_sse - right_sse

            if gain > best_gain:
                threshold = float(
                    values[pos - 1] / 2.0 + values[pos] / 2.0
                )
                best_gain = gain
                best_split = (int(feature), threshold)

    if best_split is None:
        return node

    feature, threshold = best_split
    left_mask = X[:, feature] <= threshold
    right_mask = ~left_mask

    if left_mask.sum() < MIN_LEAF or right_mask.sum() < MIN_LEAF:
        return node

    node.update({
        "feature": feature,
        "threshold": threshold,
        "left": build_tree(X[left_mask], y[left_mask], rng, depth + 1),
        "right": build_tree(X[right_mask], y[right_mask], rng, depth + 1),
    })
    return node


def predict_tree(tree, row):
    while "feature" in tree:
        if row[tree["feature"]] <= tree["threshold"]:
            tree = tree["left"]
        else:
            tree = tree["right"]
    return tree["value"]


def predict_forest(trees, X):
    predictions = np.zeros(len(X), dtype=float)
    for i, row in enumerate(X):
        predictions[i] = np.mean([
            predict_tree(tree, row) for tree in trees
        ])
    return predictions


def mae(y, pred):
    return float(np.mean(np.abs(y - pred)))


def r2(y, pred):
    denominator = float(np.sum((y - y.mean()) ** 2))
    if denominator == 0:
        return 0.0
    return float(1 - np.sum((y - pred) ** 2) / denominator)


def main():
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Synthetic dataset not found: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)
    required = NUMERIC + CATEGORICAL + [TARGET, "data_origin"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    if not df["data_origin"].eq("synthetic").all():
        raise ValueError("Expected only synthetic training data.")

    df = df[NUMERIC + CATEGORICAL + [TARGET]].copy()
    df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")
    df = df.dropna(subset=[TARGET]).reset_index(drop=True)

    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        df[col] = df[col].fillna(df[col].median())

    for col in CATEGORICAL:
        df[col] = df[col].fillna("Unknown").astype(str)

    y = df[TARGET].to_numpy(dtype=float)
    X_df = pd.get_dummies(
        df[NUMERIC + CATEGORICAL],
        columns=CATEGORICAL,
        dtype=float,
    )
    feature_names = X_df.columns.tolist()
    X = X_df.to_numpy(dtype=float)

    rng = np.random.default_rng(SEED)
    indices = rng.permutation(len(y))
    split = int(len(y) * 0.8)
    train_idx, test_idx = indices[:split], indices[split:]

    X_train, y_train = X[train_idx], y[train_idx]
    X_test, y_test = X[test_idx], y[test_idx]

    baseline = np.full(len(y_test), y_train.mean())
    print("Training custom Random Forest-style regressor...")
    trees = []

    for i in range(N_TREES):
        bootstrap = rng.integers(0, len(y_train), size=len(y_train))
        tree = build_tree(X_train[bootstrap], y_train[bootstrap], rng)
        trees.append(tree)
        print(f"Trained tree {i + 1}/{N_TREES}")

    predictions = predict_forest(trees, X_test)

    metrics = {
        "model": "Custom Random Forest-style regression",
        "dataset": "soc_synthetic.csv",
        "data_origin": "synthetic",
        "rows": int(len(df)),
        "train_rows": int(len(train_idx)),
        "test_rows": int(len(test_idx)),
        "trees": N_TREES,
        "max_depth": MAX_DEPTH,
        "baseline_mae": mae(y_test, baseline),
        "model_mae": mae(y_test, predictions),
        "baseline_r2": r2(y_test, baseline),
        "model_r2": r2(y_test, predictions),
        "note": (
            "Synthetic demonstration only. Metrics measure recovery of "
            "synthetic data patterns, not real-world SOC prediction."
        ),
    }

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    model = {
        "model_type": "custom_random_forest_style_regressor",
        "feature_names": feature_names,
        "trees": trees,
        "target": TARGET,
        "numeric_features": NUMERIC,
        "categorical_features": CATEGORICAL,
        "categorical_values": {
            col: sorted(df[col].unique().tolist())
            for col in CATEGORICAL
        },
        "numeric_medians": {
            col: float(df[col].median()) for col in NUMERIC
        },
        "metrics": metrics,
    }

    with open(MODEL_DIR / "soc_model.json", "w", encoding="utf-8") as f:
        json.dump(model, f)

    with open(MODEL_DIR / "soc_model_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print("\n--- TEST RESULTS ---")
    print(f"Baseline MAE: {metrics['baseline_mae']:.3f} g/kg")
    print(f"Model MAE:    {metrics['model_mae']:.3f} g/kg")
    print(f"Baseline R²:  {metrics['baseline_r2']:.4f}")
    print(f"Model R²:     {metrics['model_r2']:.4f}")
    print(f"\nSaved model: {MODEL_DIR / 'soc_model.json'}")
    print(f"Saved metrics: {MODEL_DIR / 'soc_model_metrics.json'}")
    print("Reminder: results are based on synthetic data.")


if __name__ == "__main__":
    main()
