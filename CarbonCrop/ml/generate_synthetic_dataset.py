
from pathlib import Path

import numpy as np
import pandas as pd

# --------------------------------------------------
# CarbonCrop: Synthetic SOC Dataset Generator
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "data" / "processed"
OUTPUT_FILE = OUTPUT_DIR / "soc_synthetic.csv"

# Fixed seed ensures reproducible results
SEED = 42
N_SAMPLES = 5000

rng = np.random.default_rng(SEED)

# Soil and environmental features
soil_types = ["Sandy", "Loamy", "Clayey", "Silty", "Peaty"]
soil_probabilities = [0.18, 0.32, 0.25, 0.15, 0.10]

crops = [
    "Rice", "Wheat", "Maize", "Sugarcane",
    "Millet", "Legumes", "Vegetables"
]

countries = ["India", "Indonesia", "Malaysia", "Thailand", "Vietnam"]

soil_type = rng.choice(
    soil_types, size=N_SAMPLES, p=soil_probabilities
)
crop = rng.choice(crops, size=N_SAMPLES)
country = rng.choice(countries, size=N_SAMPLES)

depth = rng.choice(
    ["0-10", "10-20", "20-30", "30-50"],
    size=N_SAMPLES,
    p=[0.40, 0.30, 0.20, 0.10]
)

pH = np.clip(rng.normal(6.3, 0.9, N_SAMPLES), 3.5, 9.0)
temperature = np.clip(rng.normal(25, 4, N_SAMPLES), 10, 38)
precipitation = np.clip(
    rng.normal(1400, 500, N_SAMPLES), 200, 3500
)
elevation = np.clip(
    rng.normal(250, 300, N_SAMPLES), 0, 2500
)

year = rng.integers(2000, 2027, N_SAMPLES)
exp_year = rng.integers(1, 15, N_SAMPLES)

main_descriptor = rng.choice(
    ["Land use", "Intervention"], size=N_SAMPLES
)
labmethod = rng.choice(
    ["CN analyzer", "Walkley and Black", "Dry combustion"],
    size=N_SAMPLES
)

# --------------------------------------------------
# Generate a synthetic SOC target in g/kg.
# These are illustrative assumptions, not measurements.
# --------------------------------------------------

soil_effect = {
    "Sandy": 8,
    "Loamy": 20,
    "Clayey": 25,
    "Silty": 22,
    "Peaty": 100,
}

crop_effect = {
    "Rice": 8,
    "Wheat": 3,
    "Maize": 2,
    "Sugarcane": 5,
    "Millet": 0,
    "Legumes": 10,
    "Vegetables": 4,
}

depth_effect = {
    "0-10": 12,
    "10-20": 6,
    "20-30": 0,
    "30-50": -7,
}

soc = np.array(
    [soil_effect[s] for s in soil_type], dtype=float
)

soc += np.array([crop_effect[c] for c in crop], dtype=float)
soc += np.array([depth_effect[d] for d in depth], dtype=float)

# Illustrative environmental relationships
soc += 2.0 * (pH - 6.0)
soc += 0.006 * (precipitation - 1400)
soc -= 0.8 * (temperature - 25)
soc -= 0.003 * elevation

# Random variation represents unmodelled influences
soc += rng.normal(0, 8, N_SAMPLES)

# Keep generated concentrations within the chosen
# illustrative range; this is not a real-world validity limit.
soc = np.clip(soc, 2, 250)
soc = np.round(soc, 2)

# Build the dataset
df = pd.DataFrame({
    "synthetic_id": [
        f"SYN{i:05d}" for i in range(1, N_SAMPLES + 1)
    ],
    "year": year,
    "country": country,
    "main_descriptor": main_descriptor,
    "depth": depth,
    "exp_year": exp_year,
    "labmethod": labmethod,
    "crop": crop,
    "soil type": soil_type,
    "pH.soil1": np.round(pH, 2),
    "average annual temperature": np.round(temperature, 2),
    "average annual precipitation": np.round(precipitation, 2),
    "average elevation": np.round(elevation, 2),
    "soc_g_kg": soc,
    "data_origin": "synthetic",
})

# Save without touching the original research files
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
df.to_csv(OUTPUT_FILE, index=False)

print("CarbonCrop synthetic dataset generated successfully!")
print(f"Rows: {len(df)}")
print(f"Columns: {len(df.columns)}")
print(f"Saved to: {OUTPUT_FILE}")

print("\nSOC target summary (g/kg):")
print(df["soc_g_kg"].describe().round(2))

print("\nSoil type counts:")
print(df["soil type"].value_counts())

print("\nData origin:")
print(df["data_origin"].value_counts())

print("\nOriginal dataset and preprocessing files were not modified.")
