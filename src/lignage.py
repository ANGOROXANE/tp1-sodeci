"""Étape B5 — Manifeste de lignage.

Relie la sortie du modèle au commit du code, à l'empreinte du lot brut, à celle
du lot propre et au résultat de la validation. Écrit à CHAQUE exécution
(l'étape DVC est déclarée always_changed) dans artefacts/lignage.json.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from src.commun import RACINE, ecrire_json, params

BRUT = RACINE / "data" / "brut" / "releves.csv"
PROPRE = RACINE / "data" / "propre" / "releves_propres.csv"
MODELE = RACINE / "modeles" / "modele.joblib"
ART = RACINE / "artefacts"
SORTIE = ART / "lignage.json"


def sha256_fichier(chemin: Path) -> str:
    """Empreinte SHA-256 du contenu exact d'un fichier."""
    h = hashlib.sha256()
    with chemin.open("rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def lire_json(chemin: Path) -> dict:
    if not chemin.exists():
        raise FileNotFoundError(f"artefact manquant : {chemin.relative_to(RACINE)}")
    return json.loads(chemin.read_text(encoding="utf-8"))


def _git(*args: str) -> str | None:
    try:
        sortie = subprocess.run(["git", *args], cwd=RACINE, capture_output=True,
                                text=True, check=True)
        return sortie.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def version_code() -> dict:
    """Commit du code ayant produit le modèle, et état de l'arbre de travail."""
    commit = _git("rev-parse", "HEAD")
    modifie = _git("status", "--porcelain")
    return {
        "commit": commit or "inconnu",
        "modifications_non_commitees": bool(modifie) if modifie is not None else None,
    }


def construire(p: dict) -> dict:
    validation = lire_json(ART / "validation.json")
    quarantaine = lire_json(ART / "quarantaine.json")
    modele = lire_json(ART / "modele.json")
    surveillance = lire_json(ART / "surveillance.json")
    return {
        "genere_le": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "code": version_code(),
        "lot_brut": {
            "fichier": str(BRUT.relative_to(RACINE)),
            "sha256": sha256_fichier(BRUT),
            "lignes": quarantaine["nombre_initial"],
        },
        "validation": {
            "statut": validation.get("statut"),
            "artefact": "artefacts/validation.json",
        },
        "lot_propre": {
            "fichier": str(PROPRE.relative_to(RACINE)),
            "sha256": sha256_fichier(PROPRE),
            "lignes": quarantaine["nombre_propre"],
            "empreinte_nettoyage": quarantaine.get("empreinte_donnees_propres"),
            "taux_quarantaine": quarantaine["taux_quarantaine"],
        },
        "modele": {
            "fichier": str(MODELE.relative_to(RACINE)),
            "sha256": sha256_fichier(MODELE),
            "statut": modele["statut"],
            "auc": modele["auc_modele"],
            "seuil_auc": modele["seuil_auc"],
        },
        "surveillance_quarantaine": surveillance["statut"],
        "parametres": {"graine": p["graine"], "modele": p["modele"],
                       "surveillance": p["surveillance"], "qualite": p["qualite"]},
    }


def main() -> None:
    manifeste = construire(params())
    ecrire_json(SORTIE, manifeste)
    print(f"[lignage] commit {manifeste['code']['commit'][:10]} | "
          f"brut {manifeste['lot_brut']['sha256'][:10]} | "
          f"propre {manifeste['lot_propre']['sha256'][:10]} | "
          f"modèle {manifeste['modele']['statut']}")


if __name__ == "__main__":
    main()