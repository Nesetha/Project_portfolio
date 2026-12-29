
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "ml" / "models" / "soc_model.json"


def load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model not found: {MODEL_PATH}. Train the model first."
        )

    with open(MODEL_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def predict_tree(tree, row):
    while "feature" in tree:
        if row[tree["feature"]] <= tree["threshold"]:
            tree = tree["left"]
        else:
            tree = tree["right"]
    return tree["value"]


def prepare_features(soil_details, model):
    numeric = model["numeric_features"]
    categorical = model["categorical_features"]

    required = numeric + categorical
    missing = [name for name in required if name not in soil_details]
    if missing:
        raise ValueError(f"Missing soil details: {missing}")

    row = pd.DataFrame([soil_details], columns=required)

    for col in numeric:
        row[col] = pd.to_numeric(row[col], errors="coerce")
        row[col] = row[col].fillna(model["numeric_medians"][col])

    for col in categorical:
        row[col] = row[col].fillna("Unknown").astype(str)

    encoded = pd.get_dummies(
        row[numeric + categorical],
        columns=categorical,
        dtype=float,
    )

    # Match the exact feature order used during training.
    encoded = encoded.reindex(
        columns=model["feature_names"],
        fill_value=0,
    )

    return encoded.to_numpy(dtype=float)[0]


def predict_soc(soil_details):
    model = load_model()
    features = prepare_features(soil_details, model)

    tree_predictions = [
        predict_tree(tree, features)
        for tree in model["trees"]
    ]
    estimate = float(np.mean(tree_predictions))

    return {
        "estimated_soc_g_kg": round(estimate, 2),
        "unit": "g/kg",
        "model": model["model_type"],
        "data_origin": "synthetic",
        "interpretation": (
            "Demonstration estimate from a model trained on synthetic data; "
            "not a validated real-world soil measurement."
        ),
    }


if __name__ == "__main__":
    example_soil = {
        "year": 2025,
        "exp_year": 5,
        "pH.soil1": 6.5,
        "average annual temperature": 27.0,
        "average annual precipitation": 1200.0,
        "average elevation": 100.0,
        "country": "India",
        "main_descriptor": "Demo",
        "depth": "0-10",
        "labmethod": "Demo",
        "crop": "Rice",
        "soil type": "Loamy",
    }

    result = predict_soc(example_soil)
    print(json.dumps(result, indent=2))
