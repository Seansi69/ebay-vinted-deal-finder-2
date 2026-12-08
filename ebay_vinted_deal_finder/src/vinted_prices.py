import json
from pathlib import Path
import pandas as pd
from src.config import CATEGORIES
PATH = Path(__file__).resolve().parent.parent / "price_estimates.json"

def load_price_estimates():
    if PATH.exists():
        try: return json.loads(PATH.read_text())
        except Exception: pass
    return {k: {"resale_low": v["resale_low"], "resale_high": v["resale_high"],
                "evidence_type": "user_target_assumption"} for k,v in CATEGORIES.items()}

def save_price_estimates(frame):
    data = {}
    for _, r in frame.iterrows():
        data[str(r["category"])] = {"resale_low": float(r["resale_low"]),
            "resale_high": float(r["resale_high"]), "evidence_type": str(r["evidence_type"])}
    PATH.write_text(json.dumps(data, indent=2))

def estimate_for(category):
    return load_price_estimates().get(category, {})
