"""Étape B2 — Entraînement du modèle et portes de qualité avant promotion.

Découpage chronologique (jamais aléatoire), entraînement d'une régression
logistique, puis deux portes BLOQUANTES :
  1. seuil métier : l'AUC sur la période de test doit dépasser params.yaml ;
  2. supériorité sur une règle naïve : un modèle qui ne la bat pas ne se déploie pas.
Le taux de fausses alertes est mesuré et reporté dans artefacts/modele.json.
"""
from __future__ import annotations

import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from src.commun import RACINE, ecrire_json, params

FEATURES = [
    "ecart_moyenne_historique",
    "ratio_minimum_historique",
    "nombre_mois_historiques",
]
CIBLE = "fuite_declaree"
ENTREE = RACINE / "data" / "features" / "releves_features.csv"
MODELE = RACINE / "modeles" / "modele.joblib"


class ModeleRejete(Exception):
    """Levée dès qu'une porte de qualité du modèle échoue."""


def decouper(df: pd.DataFrame, p: dict):
    """Découpage chronologique : les N premiers mois entraînent, le reste teste."""
    coupure = pd.Timestamp(p["donnees"]["date_debut"]) + pd.DateOffset(
        months=p["modele"]["mois_entrainement"])
    return df[df["date_releve"] < coupure], df[df["date_releve"] >= coupure], coupure


def taux_fausses_alertes(y_vrai: pd.Series, alerte: pd.Series) -> dict:
    """Fausses alertes = alertes qui ne sont pas de vraies fuites (ce que subit le terrain)."""
    n_alertes = int(alerte.sum())
    faux_positifs = int((alerte & (y_vrai == 0)).sum())
    n_sains = int((y_vrai == 0).sum())
    return {
        "alertes": n_alertes,
        "fausses_alertes": faux_positifs,
        "part_fausses_alertes": faux_positifs / n_alertes if n_alertes else 0.0,
        "taux_faux_positifs": faux_positifs / n_sains if n_sains else 0.0,
    }


def entrainer(df: pd.DataFrame, p: dict) -> dict:
    cfg = p["modele"]
    train, test, coupure = decouper(df, p)

    modele = LogisticRegression(
        max_iter=1000, class_weight="balanced", random_state=p["graine"]
    ).fit(train[FEATURES], train[CIBLE])
    proba = pd.Series(modele.predict_proba(test[FEATURES])[:, 1], index=test.index)
    auc_modele = roc_auc_score(test[CIBLE], proba)

    # Règle naïve, en une ligne : alerte si la consommation dépasse X fois le minimum historique.
    regle_naive = test["ratio_minimum_historique"] > cfg["facteur_regle_naive"]
    auc_naive = roc_auc_score(test[CIBLE], test["ratio_minimum_historique"])

    alerte_modele = proba >= cfg["seuil_decision"]
    rapport = {
        "coupure": str(coupure.date()),
        "lignes_train": len(train),
        "lignes_test": len(test),
        "taux_fuite_train": float(train[CIBLE].mean()),
        "taux_fuite_test": float(test[CIBLE].mean()),
        "auc_modele": float(auc_modele),
        "auc_regle_naive": float(auc_naive),
        "seuil_auc": cfg["seuil_auc"],
        "fausses_alertes_modele": taux_fausses_alertes(test[CIBLE], alerte_modele),
        "fausses_alertes_regle_naive": taux_fausses_alertes(test[CIBLE], regle_naive),
        "porte_1_seuil_auc": bool(auc_modele > cfg["seuil_auc"]),
        "porte_2_bat_regle_naive": bool(auc_modele > auc_naive),
    }
    return {"rapport": rapport, "modele": modele}


def main() -> None:
    p = params()
    df = pd.read_csv(ENTREE, parse_dates=["date_releve"])
    resultat = entrainer(df, p)
    r = resultat["rapport"]
    promu = r["porte_1_seuil_auc"] and r["porte_2_bat_regle_naive"]
    r["statut"] = "PROMU" if promu else "REJETE"
    ecrire_json(RACINE / "artefacts" / "modele.json", r)

    print(f"[entrainer] coupure {r['coupure']} | train {r['lignes_train']:,} | test {r['lignes_test']:,}")
    print(f"[entrainer] AUC modèle {r['auc_modele']:.4f} | règle naïve {r['auc_regle_naive']:.4f} | seuil {r['seuil_auc']}")
    fa = r["fausses_alertes_modele"]
    print(f"[entrainer] fausses alertes : {fa['fausses_alertes']}/{fa['alertes']} "
          f"({fa['part_fausses_alertes']:.2%} des alertes)")

    if not r["porte_1_seuil_auc"]:
        raise ModeleRejete(f"porte 1 : AUC {r['auc_modele']:.4f} <= seuil {r['seuil_auc']}")
    if not r["porte_2_bat_regle_naive"]:
        raise ModeleRejete("porte 2 : le modèle ne bat pas la règle naïve")

    MODELE.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(resultat["modele"], MODELE)
    print(f"[entrainer] modèle promu → {MODELE.relative_to(RACINE)}")


if __name__ == "__main__":
    main()