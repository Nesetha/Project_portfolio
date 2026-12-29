
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
INPUT_FILE = ROOT / "data" / "SOC_dataset.xlsx"
OUTPUT_DIR = ROOT / "data" / "processed"

# Supported SOC concentration conversions to g/kg.
# Values representing stocks or area-based quantities are excluded.
UNIT_TO_G_KG = {
    "g_kg": 1.0,
    "mg_kg": 0.001,
    "mg_g": 1.0,
    "%": 10.0,
    "g_g": 1000.0,
}

def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_excel(INPUT_FILE, sheet_name="SOC", engine="openpyxl")
    initial_rows = len(df)

    df["soc.value"] = pd.to_numeric(df["soc.value"], errors="coerce")
    df["soc.value_units"] = (
        df["soc.value_units"].astype("string").str.strip()
    )

    df["conversion_factor"] = df["soc.value_units"].map(UNIT_TO_G_KG)
    df["soc_g_kg"] = df["soc.value"] * df["conversion_factor"]

    # Keep only rows with a valid concentration target.
    valid = (
        df["soc.value"].notna()
        & df["conversion_factor"].notna()
        & df["soc_g_kg"].notna()
        & df["soc_g_kg"].gt(0)
        & df["doi"].notna()
    )
    clean = df.loc[valid].copy()

    # Basic sanity review: flag extreme values rather than silently
    # deleting them without checking their source.
    extreme = clean["soc_g_kg"].gt(500)
    extreme_count = int(extreme.sum())

    # Exclude identifiers and fields that directly reveal the target.
    # DOI is retained for group splitting, not used as a model feature.
    excluded = {
        "id", "authors", "doi", "soc.value", "soc.value_units",
        "soc.error", "soc.error_type", "som.value", "som.value_units",
        "conversion_factor", "soc_g_kg", "comments",
    }

    candidate_features = [
        "year",
        "country",
        "main_descriptor",
        "secondary_descriptor",
        "additional_descriptor",
        "depth",
        "exp_year",
        "labmethod",
        "crop",
        "soil type",
        "pH.soil1",
        "average annual temperature",
        "average annual precipitation",
        "average elevation",
    ]
    features = [c for c in candidate_features if c not in excluded and c in clean.columns]

    # Keep metadata and selected features for model development.
    output_columns = ["doi", "soc_g_kg"] + features
    model_data = clean[output_columns].copy()

    # Convert common numeric fields; categorical fields stay categorical.
    numeric_features = [
        "year", "exp_year", "pH.soil1",
        "average annual temperature",
        "average annual precipitation",
        "average elevation",
    ]
    for col in numeric_features:
        if col in model_data.columns:
            model_data[col] = pd.to_numeric(model_data[col], errors="coerce")

    output_file = OUTPUT_DIR / "soc_clean.csv"
    model_data.to_csv(output_file, index=False)

    report = {
        "input_rows": int(initial_rows),
        "rows_with_supported_concentration_units": int(len(clean)),
        "rows_removed": int(initial_rows - len(clean)),
        "supported_units": sorted(UNIT_TO_G_KG),
        "unique_dois": int(clean["doi"].nunique()),
        "feature_columns": features,
        "rows_above_500_g_kg_flagged_for_review": extreme_count,
        "target": "soc_g_kg",
        "warning": (
            "Review flagged extremes and unit definitions before training. "
            "This dataset measures SOC, not change in SOC over time."
        ),
    }

    report_file = OUTPUT_DIR / "preprocessing_report.json"
    report_file.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("CarbonCrop preprocessing complete")
    print(f"Input rows: {initial_rows}")
    print(f"Rows retained: {len(clean)}")
    print(f"Rows removed: {initial_rows - len(clean)}")
    print(f"Unique research DOIs: {clean['doi'].nunique()}")
    print(f"Extreme values flagged for review: {extreme_count}")
    print(f"Features: {features}")
    print(f"Saved dataset: {output_file}")
    print(f"Saved report: {report_file}")
    print("\nReview the report before training the model.")

if __name__ == "__main__":
    main()
