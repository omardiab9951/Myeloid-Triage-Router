import numpy as np
import pandas as pd

from config import CBC11, DEMOG, RAW_DATA_PATH


def load_real(path=RAW_DATA_PATH):
    sheets = [
        ("Real Non-CML MN", "MN", "real_nonCML"),
        ("Real CML", "CML", "real_CML"),
        ("Real NGS Negative", "NEG", "real_NEG"),
    ]
    parts = []
    for sheet, label, source in sheets:
        df = pd.read_excel(path, sheet_name=sheet)
        table = df[DEMOG + CBC11].copy()
        table["Gender"] = table["Gender"].replace({"Male": 1, "Female": 0})
        table["label"] = label
        table["source"] = source
        subcat = "Myeloid Neoplasm Sub-Category"
        table["subcat"] = df[subcat].values if subcat in df.columns else label
        parts.append(table)

    real = pd.concat(parts, ignore_index=True)
    real.insert(0, "row_id", np.arange(len(real)))
    return real[["row_id", *DEMOG, *CBC11, "label", "source", "subcat"]]


def load_synthetic(path=RAW_DATA_PATH):
    df = pd.read_excel(path, sheet_name="Synthetic Genomics")
    subcat = df["Myeloid Neoplasm Sub-Category"].str.strip().replace(
        {"ACUTE LEUKEMIA": "Acute Leukemia"}
    )
    table = df[CBC11].copy()
    table["subcat"] = subcat.values
    table["label"] = np.select(
        [subcat.eq("CML New Case"), subcat.eq("CML Follow-up")],
        ["CML", "CML_FU"],
        default="MN",
    )
    table["source"] = "synthetic"
    table.insert(0, "row_id", np.arange(len(table)))
    return table[["row_id", *CBC11, "subcat", "label", "source"]]
