from pathlib import Path

SEED = 42

CBC11 = ["Hgb", "Hct", "MCV", "MCH", "RDW%", "PLT", "WBC", "NEUTRO%", "LYMPH%", "MONO%", "EOSINO%"]
DEMOG = ["Age", "Gender"]
LABELS = ["CML", "MN", "NEG"]

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "Elsafty_Reports_of_Myeloid_Neoplasms_2024.xlsx"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"
REAL_CLEAN_PATH = PROCESSED_DATA_DIR / "real_clean.csv"
SYNTHETIC_CLEAN_PATH = PROCESSED_DATA_DIR / "synthetic_clean.csv"
SPLIT_PATH = PROCESSED_DATA_DIR / "split.json"
RESULTS_DIR = PROJECT_ROOT / "results"
MODELS_DIR = RESULTS_DIR / "models"
PREDICTIONS_DIR = RESULTS_DIR / "predictions"
TABLES_DIR = RESULTS_DIR / "tables"
FINAL_DIR = PROJECT_ROOT / "data" / "final"
