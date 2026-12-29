
from pathlib import Path
import pandas as pd

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "SOC_dataset.xlsx"


def inspect_dataset():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

    print("=" * 65)
    print("CARBONCROP - DATASET INSPECTION")
    print("=" * 65)
    print(f"File: {DATA_FILE}")

    workbook = pd.ExcelFile(DATA_FILE, engine="openpyxl")
    print("\nWorksheets:", workbook.sheet_names)

    for sheet_name in workbook.sheet_names:
        print("\n" + "=" * 65)
        print(f"WORKSHEET: {sheet_name}")
        print("=" * 65)

        df = pd.read_excel(
            workbook,
            sheet_name=sheet_name,
            engine="openpyxl"
        )

        print(f"Rows: {df.shape[0]}")
        print(f"Columns: {df.shape[1]}")

        print("\nColumn names:")
        for column in df.columns:
            print(f"  - {column}")

        print("\nNon-null values and missing percentages:")
        summary = pd.DataFrame({
            "non_null": df.notna().sum(),
            "missing_pct": (df.isna().mean() * 100).round(1),
            "data_type": df.dtypes.astype(str)
        })
        print(summary.to_string())

        # Inspect likely SOC target, unit, and research identifiers.
        keywords = [
            "soc", "organic carbon", "carbon content",
            "unit", "doi", "article", "depth",
            "bulk density", "crop", "land use"
        ]

        relevant = [
            col for col in df.columns
            if any(word in str(col).lower() for word in keywords)
        ]

        print("\nRelevant columns and sample values:")
        for col in relevant:
            print(f"\n{col}")
            print(df[col].dropna().astype(str).unique()[:12])

        print("\nFirst 3 rows:")
        print(df.head(3).to_string(index=False, max_cols=12))

    print("\nInspection complete. No data was modified.")


if __name__ == "__main__":
    inspect_dataset()
