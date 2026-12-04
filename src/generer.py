"""Étape 1 — Simule la livraison mensuelle du système de relève SODECI.

Dans un vrai projet, ce module serait un connecteur vers la base de relève.
Ici il produit un lot réaliste, avec les imperfections du terrain, de façon
déterministe : même graine, même lot, à l'octet près.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.commun import RACINE, empreinte, ecrire_json, params

SORTIE = RACINE / "data" / "brut" / "releves.csv"


def generer(p: dict) -> pd.DataFrame:
    cfg, graine = p["donnees"], p["graine"]
    rng = np.random.default_rng(graine)
    n, mois_total = cfg["n_compteurs"], cfg["n_mois"]

    communes = rng.choice(["Yopougon", "Cocody", "Abobo", "Treichville"],
                          n, p=[0.35, 0.20, 0.30, 0.15])
    base = rng.lognormal(mean=2.5, sigma=0.5, size=n)
    a_fuite = rng.random(n) < 0.08
    debut_fuite = rng.integers(4, mois_total, n)
    ampleur = rng.uniform(0.6, 2.5, n)

    lignes, index_cumule = [], np.zeros(n)
    for m in range(mois_total):
        date = pd.Timestamp(cfg["date_debut"]) + pd.DateOffset(months=m)
        saison = 1.0 + 0.18 * np.cos(2 * np.pi * (date.month - 2) / 12)
        fuite = np.where(a_fuite & (m >= debut_fuite), ampleur, 0.0)
        conso = np.maximum(
            base * saison * (1 + fuite) * rng.normal(1, 0.10, n), 0.1)
        debut = index_cumule.copy()
        index_cumule = index_cumule + conso
        lignes.append(pd.DataFrame({
            "compteur_id": np.arange(n),
            "commune": communes,
            "date_releve": date,
            "index_debut": debut.round(2),
            "index_fin": index_cumule.round(2),
            "consommation_m3": conso.round(2),
            "fuite_declaree": (a_fuite & (m >= debut_fuite)).astype(int),
        }))

    df = pd.concat(lignes, ignore_index=True)

    # Imperfections du terrain, injectées volontairement
    rng2 = np.random.default_rng(graine + 1)
    df.loc[rng2.random(len(df)) < 0.025, "consommation_m3"] = np.nan   # relevés manqués
    df.loc[rng2.random(len(df)) < 0.004, "index_fin"] = 0.0            # compteurs remplacés
    return df


def main() -> None:
    p = params()
    df = generer(p)
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(SORTIE, index=False)
    ecrire_json(RACINE / "artefacts" / "generer.json", {
        "lignes": len(df),
        "compteurs": int(df.compteur_id.nunique()),
        "mois": int(df.date_releve.nunique()),
        "empreinte": empreinte(df),
    })
    print(f"[generer] {len(df):,} lignes → {SORTIE.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
