"""Utilitaires partagés : lecture des paramètres et empreintes."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import yaml

RACINE = Path(__file__).resolve().parent.parent


def params() -> dict:
    """Charge params.yaml. Aucun module ne lit un réglage ailleurs."""
    return yaml.safe_load((RACINE / "params.yaml").read_text(encoding="utf-8"))


def empreinte(df: pd.DataFrame) -> str:
    """SHA-256 tronqué du contenu : deux lots identiques ont la même empreinte."""
    return hashlib.sha256(
        pd.util.hash_pandas_object(df, index=True).values.tobytes()
    ).hexdigest()[:12]


def ecrire_json(chemin: Path, contenu: dict) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(contenu, indent=2, ensure_ascii=False),
                      encoding="utf-8")
