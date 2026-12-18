import numpy as np

from config import CBC11


FS_RAW = CBC11.copy()
NEW_FEATURES = [
    "ANC", "ALC", "AMC", "AEC", "NLR", "RBC_est", "Mentzer", "MCHC",
    "logWBC", "logPLT", "WBC_PLT_ratio",
]
FS_ENG = FS_RAW + NEW_FEATURES


def add_features(df):
    """Return a copy of df with row-wise CBC-derived features added."""
    result = df.copy()
    result["ANC"] = result["WBC"] * result["NEUTRO%"] / 100
    result["ALC"] = result["WBC"] * result["LYMPH%"] / 100
    result["AMC"] = result["WBC"] * result["MONO%"] / 100
    result["AEC"] = result["WBC"] * result["EOSINO%"] / 100
    result["NLR"] = result["ANC"] / result["ALC"].clip(lower=0.01)
    result["RBC_est"] = result["Hct"] * 10 / result["MCV"].clip(lower=1e-6)
    result["Mentzer"] = result["MCV"] / result["RBC_est"].clip(lower=1e-6)
    result["MCHC"] = result["Hgb"] / result["Hct"].clip(lower=1e-6) * 100
    result["logWBC"] = np.log1p(result["WBC"].clip(lower=0))
    result["logPLT"] = np.log1p(result["PLT"].clip(lower=0))
    result["WBC_PLT_ratio"] = result["WBC"] / result["PLT"].clip(lower=1e-6)
    return result.replace([np.inf, -np.inf], np.nan)
