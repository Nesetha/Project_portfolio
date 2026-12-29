
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_excel(ROOT / "data" / "SOC_dataset.xlsx", sheet_name="SOC")

df["soc.value"] = pd.to_numeric(df["soc.value"], errors="coerce")
df["unit"] = df["soc.value_units"].astype("string").str.strip()

conversion = {
    "g_kg": 1.0,
    "mg_kg": 0.001,
    "mg_g": 1.0,
    "%": 10.0,
    "g_g": 1000.0,
}

df["soc_g_kg_review"] = df["soc.value"] * df["unit"].map(conversion)

columns = [
    "doi",
    "country",
    "main_descriptor",
    "secondary_descriptor",
    "additional_descriptor",
    "crop",
    "soil type",
    "depth",
    "labmethod",
    "soc.value",
    "unit",
    "soc_g_kg_review",
    "som.value",
    "som.value_units",
]

extreme = df[df["soc_g_kg_review"] > 500]

print(f"Flagged records: {len(extreme)}")
print(f"Unique papers among flagged records: {extreme['doi'].nunique()}")

print("\n=== FLAGGED RECORDS WITH SAMPLE CONTEXT ===")
print(
    extreme[columns]
    .sort_values(["doi", "soc_g_kg_review"], ascending=[True, False])
    .to_string(index=False)
)

print("\n=== DISTINCT PAPERS WITH FLAGGED RECORDS ===")
print(
    extreme.groupby("doi", dropna=False)
    .agg(
        records=("soc.value", "size"),
        country=("country", "first"),
        unit=("unit", "first"),
        max_converted=("soc_g_kg_review", "max"),
        main_descriptor=("main_descriptor", "first"),
        soil_type=("soil type", "first"),
    )
    .sort_values("max_converted", ascending=False)
    .to_string()
)

print("\nNo files were modified.")
