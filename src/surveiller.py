"""Étape B4 — Surveillance du taux de quarantaine (alerte, jamais blocage).

Le contrôle de LOT (valider.py) décide si le lot entier est accepté : il bloque.
Ici on surveille la proportion de LIGNES écartées par nettoyer.py : si elle
dépasse le seuil de params.yaml, on lève une ALERTE visible mais le pipeline
continue (code de sortie 0, aucune étape en aval ne dépend de celle-ci).
"""
from __future__ import annotations

import json
import sys

from src.commun import RACINE, ecrire_json, params

ENTREE = RACINE / "artefacts" / "quarantaine.json"
SORTIE = RACINE / "artefacts" / "surveillance.json"


def evaluer(quarantaine: dict, seuil: float) -> dict:
    """Compare le taux de quarantaine au seuil et nomme le motif dominant."""
    taux = quarantaine["taux_quarantaine"]
    motifs = quarantaine["details_anomalies"]
    dominant = max(motifs, key=motifs.get)
    return {
        "taux_quarantaine": taux,
        "seuil_alerte": seuil,
        "nombre_quarantaine": quarantaine["nombre_quarantaine"],
        "nombre_initial": quarantaine["nombre_initial"],
        "motif_dominant": dominant,
        "details_anomalies": motifs,
        "statut": "ALERTE" if taux > seuil else "OK",
    }


def main() -> None:
    seuil = params()["surveillance"]["seuil_alerte_quarantaine"]
    quarantaine = json.loads(ENTREE.read_text(encoding="utf-8"))
    resultat = evaluer(quarantaine, seuil)
    ecrire_json(SORTIE, resultat)

    message = (f"[surveillance] quarantaine {resultat['taux_quarantaine']:.2%} "
               f"(seuil {seuil:.2%}) | motif dominant : {resultat['motif_dominant']}")
    if resultat["statut"] == "ALERTE":
        # Visible dans les logs, mais on ne fait PAS échouer l'étape.
        print(f"[ALERTE] {message}", file=sys.stderr)
    else:
        print(f"{message} | OK")


if __name__ == "__main__":
    main()